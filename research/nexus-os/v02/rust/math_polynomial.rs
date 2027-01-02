//! Exact bounded sequence discovery in the integer-valued Newton basis.
//! Training points have the consecutive indices 0..train; held-out points are
//! the following indices. An accepted result is a finite observational
//! certificate, not a proof of the generating process outside those indices.
//! No heap, floating point, or fitting to the held-out observations is used.

const MAX_VALUES: usize = 64;
const MAX_ABS: i64 = 1_000_000;
const BASIS: usize = 6;

/// Evaluate \(\sum_{k < ncoef} c_k \binom{n}{k}\) exactly. The bounded index
/// and checked multiplication/addition make this suitable for the native ABI.
fn predict(coefficients: &[i64; BASIS], ncoef: usize, n: usize) -> Option<i64> {
    if ncoef == 0 || ncoef > BASIS || n >= MAX_VALUES {
        return None;
    }
    let mut total = 0i64;
    let mut binomial = 1i64;
    for (k, &c) in coefficients[..ncoef].iter().enumerate() {
        if k != 0 {
            if k > n {
                binomial = 0;
            } else {
                // For integer n,k, this exact division has zero remainder.
                binomial = binomial.checked_mul((n - k + 1) as i64)? / k as i64;
            }
        }
        total = total.checked_add(c.checked_mul(binomial)?)?;
    }
    Some(total)
}

/// Discover the unique lowest-degree polynomial (degree <=5) supported by
/// the training prefix, requiring at least one redundant training observation
/// after the degree+1 coefficients, then independently check every held-out
/// sequence index (at least two). Returns coefficients padded to six, active
/// coefficient count, and denominator (always 1). Refuses unsupported,
/// underdetermined, malformed, overflowing or mismatched observations.
///
/// Increasing the degree after the first training-fit polynomial fails its
/// held-out checks is unnecessary: every eligible competing polynomial has
/// degree < train, and equality at the train distinct indices forces equality
/// as a polynomial over Q.
pub fn discover(values: &[i64], train: usize) -> Option<([i64; 6], usize, i64)> {
    if values.len() > MAX_VALUES
        || train < 2
        || train > values.len()
        || values.len() - train < 2
        || values.iter().any(|&v| !(-MAX_ABS..=MAX_ABS).contains(&v))
    {
        return None;
    }

    let mut differences = [0i64; MAX_VALUES];
    differences[..train].copy_from_slice(&values[..train]);
    let mut coefficients = [0i64; BASIS];
    let mut remaining = train;

    for degree in 0..BASIS {
        // At least two entries in this difference row: at least one redundant
        // training observation beyond the degree+1 fitting observations.
        if remaining < 2 {
            return None;
        }
        coefficients[degree] = differences[0];
        if differences[..remaining].iter().all(|&d| d == differences[0]) {
            let ncoef = degree + 1;
            // Do not specify or alter coefficients based on holdout. Check the
            // reconstructed result using the Newton formula on both panels.
            for (n, &y) in values.iter().enumerate() {
                if predict(&coefficients, ncoef, n)? != y {
                    return None;
                }
            }
            return Some((coefficients, ncoef, 1));
        }
        for j in 0..remaining - 1 {
            differences[j] = differences[j + 1].checked_sub(differences[j])?;
        }
        remaining -= 1;
    }
    None
}
