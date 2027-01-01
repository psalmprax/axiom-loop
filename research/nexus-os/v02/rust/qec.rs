//! Bounded exact categorical detector/logical parity inference.
//! No allocator, std, floating point, approximate decoder or physical-device claim.
//! Each location is mutually exclusive; different locations are independent.
//! The joint probability is an integer numerator over the product of supplied
//! location denominators. Syndrome is the low detector bits; logical outcome
//! is the high bits. A location's omitted probability is identity mask zero.
//! The MAP decision minimizes **modeled** terminal logical classification error.
use core::{mem::{align_of, size_of}, ptr, slice};

const MAX_BITS: usize = 12;
const MAX_LOGICAL: u32 = 4;
const MAX_LOCATIONS: usize = 64;
const MAX_ALTS_PER_LOCATION: usize = 64;
const MAX_ALTS: usize = 2048;
const MAX_TRANSITIONS: u32 = 4_000_000;
const DENSE: u8 = 0;
const PREFIX: u8 = 1;
const ADAPTIVE: u8 = 2;

pub const QEC_OK: i32 = 0;
pub const QEC_DOMAIN: i32 = -1;
pub const QEC_ARITHMETIC: i32 = -2;
pub const QEC_WORK: i32 = -3;
pub const QEC_POINTER: i32 = -4;

#[repr(C)]
#[derive(Clone, Copy, Debug, Default)]
pub struct QecLocation { pub offset: u32, pub len: u32, pub denominator: u64 }
#[repr(C)]
#[derive(Clone, Copy, Debug, Default)]
pub struct QecAlternative { pub mask: u32, pub reserved: u32, pub weight: u64 }
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct QecWide { pub lo: u64, pub hi: u64 }
impl QecWide {
    const ZERO: Self = Self { lo: 0, hi: 0 };
    fn from128(a: u128) -> Self { Self { lo: a as u64, hi: (a >> 64) as u64 } }
    fn value(self) -> u128 { (u128::from(self.hi) << 64) | u128::from(self.lo) }
}
#[repr(C)]
#[derive(Clone, Copy, Debug, Default)]
pub struct QecResult {
    pub denominator: QecWide,
    pub failure: QecWide,
    pub support: u32,
    pub transitions: u32,
    pub state_visits: u32,
    pub grouped_terms: u32,
}

/// Span of all masks encountered so far. The vectors form an independent
/// GF(2) basis; pivot reduction never changes the represented subspace.
#[derive(Clone, Copy)]
struct Span { pivot: [u32; MAX_BITS], vectors: [u32; MAX_BITS], rank: usize }
impl Span {
    fn new() -> Self { Self { pivot: [0; MAX_BITS], vectors: [0; MAX_BITS], rank: 0 } }
    fn insert(&mut self, mut value: u32) {
        while value != 0 {
            let bit = value.trailing_zeros() as usize;
            if self.pivot[bit] != 0 { value ^= self.pivot[bit]; }
            else {
                self.pivot[bit] = value;
                self.vectors[self.rank] = value;
                self.rank += 1;
                return;
            }
        }
    }
    fn iter(&self) -> SpanIter<'_> { SpanIter { span: self, next: 0, word: 0 } }
}
struct SpanIter<'a> { span: &'a Span, next: usize, word: u32 }
impl Iterator for SpanIter<'_> {
    type Item = usize;
    fn next(&mut self) -> Option<usize> {
        if self.next >= (1usize << self.span.rank) { return None; }
        if self.next != 0 { self.word ^= self.span.vectors[self.next.trailing_zeros() as usize]; }
        self.next += 1;
        Some(self.word as usize)
    }
}

#[derive(Clone, Copy)]
struct Group { mask: usize, weight: u64 }
const ZERO_GROUP: Group = Group { mask: 0, weight: 0 };

fn dimensions(detector_bits: u32, logical_bits: u32) -> Result<(usize, usize, usize), i32> {
    if !(1..=MAX_LOGICAL).contains(&logical_bits) || detector_bits > MAX_BITS as u32 || detector_bits + logical_bits > MAX_BITS as u32 { return Err(QEC_DOMAIN); }
    let syndromes = 1usize << detector_bits;
    let logicals = 1usize << logical_bits;
    Ok((syndromes * logicals, syndromes, logicals))
}

/// Validate the full flattened catalog before any arithmetic or indexing.
fn validate(states: usize, locations: &[QecLocation], alternatives: &[QecAlternative]) -> Result<u128, i32> {
    if locations.is_empty() || locations.len() > MAX_LOCATIONS || alternatives.len() > MAX_ALTS { return Err(QEC_DOMAIN); }
    let mut denom = 1u128;
    let mut offset = 0usize;
    for loc in locations {
        let len = loc.len as usize;
        if loc.offset as usize != offset || len > MAX_ALTS_PER_LOCATION || loc.denominator == 0 { return Err(QEC_DOMAIN); }
        let end = offset.checked_add(len).ok_or(QEC_DOMAIN)?;
        let alts = alternatives.get(offset..end).ok_or(QEC_DOMAIN)?;
        let mut sum = 0u64;
        for alt in alts {
            if alt.mask as usize >= states || alt.reserved != 0 { return Err(QEC_DOMAIN); }
            sum = sum.checked_add(alt.weight).ok_or(QEC_ARITHMETIC)?;
        }
        if sum > loc.denominator { return Err(QEC_DOMAIN); }
        denom = denom.checked_mul(u128::from(loc.denominator)).ok_or(QEC_ARITHMETIC)?;
        offset = end;
    }
    if offset != alternatives.len() { return Err(QEC_DOMAIN); }
    Ok(denom)
}

/// Merge equal categorical signatures **within** a location only. Distinct
/// physical locations remain independent. Explicit zero-mask alternatives are
/// added to the omitted identity mass, not silently discarded.
fn group(loc: &QecLocation, alts: &[QecAlternative], out: &mut [Group; MAX_ALTS_PER_LOCATION + 1]) -> Result<usize, i32> {
    let mut residual = loc.denominator;
    let mut count = 1usize;
    out[0] = ZERO_GROUP;
    for alt in alts {
        residual = residual.checked_sub(alt.weight).ok_or(QEC_DOMAIN)?;
        if alt.weight == 0 { continue; }
        let mask = alt.mask as usize;
        if let Some(g) = out[..count].iter_mut().find(|g| g.mask == mask) {
            g.weight = g.weight.checked_add(alt.weight).ok_or(QEC_ARITHMETIC)?;
        } else {
            out[count] = Group { mask, weight: alt.weight };
            count += 1;
        }
    }
    out[0].weight = out[0].weight.checked_add(residual).ok_or(QEC_ARITHMETIC)?;
    if out[0].weight == 0 { out[0] = out[count - 1]; count -= 1; }
    Ok(count)
}

fn accumulate(word: usize, source: &[QecWide], dest: &mut [QecWide], groups: &[Group], transitions: &mut u32) -> Result<(), i32> {
    let mass = source[word].value();
    if mass == 0 { return Ok(()); }
    *transitions = transitions.checked_add(groups.len() as u32).ok_or(QEC_WORK)?;
    if *transitions > MAX_TRANSITIONS { return Err(QEC_WORK); }
    for g in groups {
        let idx = word ^ g.mask;
        let step = mass.checked_mul(u128::from(g.weight)).ok_or(QEC_ARITHMETIC)?;
        dest[idx] = QecWide::from128(dest[idx].value().checked_add(step).ok_or(QEC_ARITHMETIC)?);
    }
    Ok(())
}

/// Exact reference and optimized inference differ only by enumeration of
/// prefix mask spans. Both preserve the same categorical integer mass.
/// Scratch is split into two `states` arrays, one source and one destination.
/// On success the final full joint distribution is in the first array.
fn decode(detector_bits: u32, logical_bits: u32, locations: &[QecLocation], alternatives: &[QecAlternative], scratch: &mut [QecWide], decisions: &mut [u8], mode: u8) -> Result<QecResult, i32> {
    let (states, syndromes, logicals) = dimensions(detector_bits, logical_bits)?;
    if scratch.len() < 2 * states || decisions.len() < syndromes { return Err(QEC_DOMAIN); }
    let denominator = validate(states, locations, alternatives)?;
    let (mut source, mut dest) = scratch[..2 * states].split_at_mut(states);
    source.fill(QecWide::ZERO); dest.fill(QecWide::ZERO);
    source[0] = QecWide::from128(1);
    let mut span = Span::new();
    let mut transitions = 0u32;
    let mut state_visits = (2 * states) as u32;
    let mut grouped_terms = 0u32;
    let mut swapped = false;
    let mut grouped = [ZERO_GROUP; MAX_ALTS_PER_LOCATION + 1];
    for loc in locations {
        let offset = loc.offset as usize;
        let count = group(loc, &alternatives[offset..offset+loc.len as usize], &mut grouped)?;
        let terms = &grouped[..count];
        grouped_terms += count as u32;
        let mut expanded = span;
        // Preserve the contiguous dense incumbent for small tables (≤128
        // entries) and use it when the prefix spans the entire table.
        // Both decisions are resource-structural, not fitted to risk labels.
        let prefix_enabled = mode == PREFIX || (mode == ADAPTIVE && states > 128);
        if prefix_enabled {
            for g in terms { expanded.insert(g.mask as u32); }
            // Old destination support is a subset of the expanded prefix span,
            // because the represented spans only grow. Clear exactly that span.
            if mode == ADAPTIVE && (1usize << expanded.rank) == states {
                dest.fill(QecWide::ZERO);
            } else {
                for word in expanded.iter() { dest[word] = QecWide::ZERO; }
            }
            state_visits += (1usize << expanded.rank) as u32;
            if mode == ADAPTIVE && (1usize << span.rank) == states {
                for word in 0..states { accumulate(word, source, dest, terms, &mut transitions)?; }
            } else {
                for word in span.iter() { accumulate(word, source, dest, terms, &mut transitions)?; }
            }
            state_visits += (1usize << span.rank) as u32;
        } else {
            dest.fill(QecWide::ZERO);
            for word in 0..states { accumulate(word, source, dest, terms, &mut transitions)?; }
            state_visits += (2 * states) as u32;
        }
        core::mem::swap(&mut source, &mut dest);
        span = expanded;
        swapped = !swapped;
    }
    // Normalization is checked independently of the MAP sum.
    let mut total = 0u128;
    let mut support = 0u32;
    for value in source.iter() {
        let mass = value.value();
        total = total.checked_add(mass).ok_or(QEC_ARITHMETIC)?;
        if mass != 0 { support += 1; }
    }
    if total != denominator { return Err(QEC_ARITHMETIC); }
    let mut success = 0u128;
    for s in 0..syndromes {
        let mut best = source[s].value();
        let mut decision = 0u8;
        for l in 1..logicals {
            let mass = source[s | (l << detector_bits)].value();
            // Stable tie-break: least logical label, including zero-mass syndromes.
            if mass > best { best = mass; decision = l as u8; }
        }
        decisions[s] = decision;
        success = success.checked_add(best).ok_or(QEC_ARITHMETIC)?;
    }
    if swapped { dest.copy_from_slice(source); state_visits += states as u32; }
    state_visits += (2 * states) as u32; // normalization and MAP sweeps
    let failure = denominator.checked_sub(success).ok_or(QEC_ARITHMETIC)?;
    Ok(QecResult { denominator: QecWide::from128(denominator), failure: QecWide::from128(failure), support, transitions, state_visits, grouped_terms })
}

fn region<T>(p: *const T, count: usize) -> Option<(usize, usize)> {
    if p.is_null() || (p as usize) % align_of::<T>() != 0 { return None; }
    let start = p as usize;
    let bytes = size_of::<T>().checked_mul(count)?;
    if bytes > isize::MAX as usize { return None; }
    Some((start, start.checked_add(bytes)?))
}

/// Callers must supply valid initialized input regions and writable output
/// regions; all used regions must be disjoint. Rust checks null/alignment,
/// lengths, integer address overflow and overlap, but cannot prove physical
/// pointer accessibility. Return !=0 means no receipt or decisions are valid.
unsafe fn ffi(detector_bits:u32, logical_bits:u32, locations:*const QecLocation, locations_len:u32, alts:*const QecAlternative, alts_len:u32, scratch:*mut QecWide, scratch_len:u32, decisions:*mut u8, decisions_len:u32, result:*mut QecResult, mode:u8) -> i32 {
    let Ok((states, syndromes, _)) = dimensions(detector_bits, logical_bits) else { return QEC_DOMAIN; };
    let ll = locations_len as usize; let al = alts_len as usize;
    if ll==0 || ll>MAX_LOCATIONS || al>MAX_ALTS || (scratch_len as usize)<2*states || (decisions_len as usize)<syndromes { return QEC_DOMAIN; }
    let regions = [region(locations,ll),region(alts,al),region(scratch,2*states),region(decisions,syndromes),region(result,1)];
    for i in 0..regions.len() {
        let Some((a,b))=regions[i] else {return QEC_POINTER;};
        for prev in &regions[..i] {
            let Some((c,d))=*prev else {return QEC_POINTER;};
            if a<b && c<d && a<d && c<b {return QEC_POINTER;}
        }
    }
    // Initialize writable storage before constructing Rust references.
    ptr::write_bytes(scratch,0,2*states);
    ptr::write_bytes(decisions,0,syndromes);
    ptr::write(result,QecResult::default());
    let l=slice::from_raw_parts(locations,ll);
    let a=slice::from_raw_parts(alts,al);
    let s=slice::from_raw_parts_mut(scratch,2*states);
    let d=slice::from_raw_parts_mut(decisions,syndromes);
    match decode(detector_bits,logical_bits,l,a,s,d,mode) {
        Ok(r)=>{ptr::write(result,r);QEC_OK},
        Err(code)=>code,
    }
}

#[no_mangle]
pub unsafe extern "C" fn nx_qec_exact(detector_bits:u32, logical_bits:u32, locations:*const QecLocation, locations_len:u32, alts:*const QecAlternative, alts_len:u32, scratch:*mut QecWide, scratch_len:u32, decisions:*mut u8, decisions_len:u32, result:*mut QecResult)->i32 {
    ffi(detector_bits,logical_bits,locations,locations_len,alts,alts_len,scratch,scratch_len,decisions,decisions_len,result,ADAPTIVE)
}
#[no_mangle]
pub unsafe extern "C" fn nx_qec_exact_dense(detector_bits:u32, logical_bits:u32, locations:*const QecLocation, locations_len:u32, alts:*const QecAlternative, alts_len:u32, scratch:*mut QecWide, scratch_len:u32, decisions:*mut u8, decisions_len:u32, result:*mut QecResult)->i32 {
    ffi(detector_bits,logical_bits,locations,locations_len,alts,alts_len,scratch,scratch_len,decisions,decisions_len,result,DENSE)
}

#[no_mangle]
pub unsafe extern "C" fn nx_qec_exact_span(detector_bits:u32, logical_bits:u32, locations:*const QecLocation, locations_len:u32, alts:*const QecAlternative, alts_len:u32, scratch:*mut QecWide, scratch_len:u32, decisions:*mut u8, decisions_len:u32, result:*mut QecResult)->i32 {
    ffi(detector_bits,logical_bits,locations,locations_len,alts,alts_len,scratch,scratch_len,decisions,decisions_len,result,PREFIX)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn terminal_repetition_reference() {
        let masks=[65,3,6,12,24,48,32];
        let l:Vec<_>=(0..7).map(|i| QecLocation{offset:i,len:1,denominator:16}).collect();
        let a:Vec<_>=masks.iter().map(|&m|QecAlternative{mask:m,reserved:0,weight:1}).collect();
        let mut x=vec![QecWide::ZERO;256]; let mut y=x.clone(); let mut z=x.clone(); let mut d=vec![0;64];let mut e=d.clone();let mut f=d.clone();
        let r=decode(6,1,&l,&a,&mut x,&mut d,ADAPTIVE).unwrap();
        let s=decode(6,1,&l,&a,&mut y,&mut e,DENSE).unwrap();
        assert_eq!(r.denominator.value(),268435456); assert_eq!(r.failure.value(),122956);
        let t=decode(6,1,&l,&a,&mut z,&mut f,PREFIX).unwrap();
        assert_eq!(&x[..128],&y[..128]); assert_eq!(d,e);
        assert_eq!(&x[..128],&z[..128]); assert_eq!(d,f);
        assert_eq!(r.state_visits,s.state_visits);assert!(t.state_visits<s.state_visits);
    }
    #[test]
    fn categorical_and_overflow_refusals() {
        let l=[QecLocation{offset:0,len:3,denominator:10}];
        let a=[QecAlternative{mask:0,reserved:0,weight:1},QecAlternative{mask:1,reserved:0,weight:2},QecAlternative{mask:1,reserved:0,weight:3}];
        let mut x=[QecWide::ZERO;4];let mut d=[0;1];
        let r=decode(0,1,&l,&a,&mut x,&mut d,ADAPTIVE).unwrap();
        assert_eq!(x[0].value(),5);assert_eq!(x[1].value(),5);assert_eq!(d[0],0);assert_eq!(r.failure.value(),5);
        let overflow=[QecLocation{offset:0,len:0,denominator:u64::MAX};3];
        assert_eq!(decode(0,1,&overflow,&[],&mut x,&mut d,ADAPTIVE).unwrap_err(),QEC_ARITHMETIC);
        let bad=[QecAlternative{mask:2,reserved:0,weight:1},a[1],a[2]];
        assert_eq!(decode(0,1,&l,&bad,&mut x,&mut d,ADAPTIVE).unwrap_err(),QEC_DOMAIN);
    }
}
