/* Transferred prior HMR temporary-AND retirement. Actual 100K/10M physical
 * wire positions, exact clean-ancilla promise, 64 signed basis lanes per
 * tile, independent X measurement outcomes. Restricted kernel experiment,
 * not general mid-circuit QOS or an existing phase-chain rewrite. */
#include <iostream>
#include <random>
#include <chrono>
#include <cstdint>
#include <string>
#include <stdexcept>
using U=uint64_t;
int main(int argc,char**argv){
 if(argc!=2)return 2;std::string s(argv[1]);if(s.empty()||s.find_first_not_of("0123456789")!=std::string::npos)return 2;U n=std::stoull(s);if(n==0||n>10000000||n%5)return 2;
 auto st=std::chrono::steady_clock::now();std::mt19937_64 prng(20261231150137),mrng(20261231150138);
 U m=0,phase_bad=0,changed_dirty=0,neg_detect=0,checks=0,measurement_ones=0,tof0=0,tof1=0;
 for(U i=0;i<n;i+=5){
  U a=prng(),b=prng(),c=prng(),y=prng(),t=0,t0=0,t1=0,r0=y,r1=y;
  // Baseline literal compute/use/uncompute.
  t0^=a&b;tof0++;r0^=t0&c;tof0++;t0^=a&b;tof0++;
  // Rewritten literal compute/use/HMR and conditional CZ phase debt.
  t1^=a&b;tof1++;r1^=t1&c;tof1++;U outcome=mrng();m++;
  U debt=outcome&t1;t1=0;U uncorrected=debt;debt^=outcome&a&b;
  phase_bad+=__builtin_popcountll(debt);neg_detect+=__builtin_popcountll(uncorrected);
  if(t0||t1||r0!=r1||r1!=(y^(a&b&c)))changed_dirty++;
  measurement_ones+=__builtin_popcountll(outcome);checks+=5*64;
 }
 auto dt=std::chrono::duration<double>(std::chrono::steady_clock::now()-st).count();
 if(phase_bad||changed_dirty||!neg_detect)return 3;
 std::cout<<"{\n\"width\":"<<n<<",\"tiles\":"<<n/5<<",\"actual_signed_basis_lanes_per_tile\":64,\"wire_bit_checks\":"<<checks<<",\"baseline_CCX\":"<<tof0<<",\"rewritten_CCX\":"<<tof1<<",\"HMR_measurement_events\":"<<m<<",\"actual_measurement_outcome_bits\":"<<m*64<<",\"measurement_ones\":"<<measurement_ones<<",\"phase_discrepancies\":"<<phase_bad<<",\"value_discrepancies\":"<<changed_dirty<<",\"omit_payment_detected_lanes\":"<<neg_detect<<",\"seconds\":"<<dt<<",\"passed\":true,\n\"scope\":\"exact local clean-AND compute/use/measurement-reset phase debt model; all other source data arbitrary dirty, separate optional gate kernel; not generic noisy measurement execution or an admitted reduction of already optimal QOS benchmarks\"\n}\n";
}
