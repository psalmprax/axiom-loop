#include <stdint.h>
#include <stddef.h>
extern "C" void field_lut(const uint16_t *x,uint16_t *y,size_t rows,unsigned n,unsigned N,const uint16_t *table){
  for(size_t r=0;r<rows;r++){
    for(unsigned i=0;i<n;i++){
      uint16_t v=0;
      for(unsigned j=0;j<n;j++)v^=table[(i*n+j)*N+x[r*n+j]];
      y[r*n+i]=v;
    }
  }
}
extern "C" void packed_chunk(const uint16_t *x,uint16_t *y,size_t rows,unsigned n,unsigned d,unsigned chunk,unsigned nt,const uint64_t *table){
  unsigned mask=(1u<<d)-1, cmask=(1u<<chunk)-1;
  for(size_t r=0;r<rows;r++){
    uint64_t w=0,u=0;
    for(unsigned j=0;j<n;j++)w|=(uint64_t)x[r*n+j]<<(j*d);
    for(unsigned j=0;j<nt;j++)u^=table[j*(1u<<chunk)+((w>>(j*chunk))&cmask)];
    for(unsigned j=0;j<n;j++)y[r*n+j]=(u>>(j*d))&mask;
  }
}
extern "C" void packed_rows(const uint16_t *x,uint16_t *y,size_t rows,unsigned n,unsigned d,const uint64_t *table){
  unsigned mask=(1u<<d)-1;
  for(size_t r=0;r<rows;r++){
    uint64_t w=0,u=0;
    for(unsigned j=0;j<n;j++)w|=(uint64_t)x[r*n+j]<<(j*d);
    for(unsigned j=0;j<n*d;j++)u|=uint64_t(__builtin_parityll(w&table[j]))<<j;
    for(unsigned j=0;j<n;j++)y[r*n+j]=(u>>(j*d))&mask;
  }
}
extern "C" void word_chunk(const uint16_t *x,uint16_t *y,size_t rows,unsigned n,unsigned d,unsigned chunk,const uint64_t *table){
  const unsigned mask=(1u<<d)-1, m=(1u<<chunk)-1, nt=(d+chunk-1)/chunk, stride=1u<<chunk;
  for(size_t r=0;r<rows;r++){
    uint64_t u=0;
    for(unsigned j=0;j<n;j++){
      unsigned w=x[r*n+j];
      for(unsigned k=0;k<nt;k++)u^=table[(j*nt+k)*stride+((w>>(k*chunk))&m)];
    }
    for(unsigned j=0;j<n;j++)y[r*n+j]=(u>>(j*d))&mask;
  }
}
template<unsigned N,unsigned D> void word_full_fixed(const uint16_t*x,uint16_t*y,size_t rows,const uint64_t*tab){
  for(size_t i=0;i<rows;i++){
    uint64_t u=0;
    for(unsigned j=0;j<N;j++)u^=tab[(j<<D)+x[i*N+j]];
    for(unsigned j=0;j<N;j++)y[i*N+j]=(u>>(j*D))&((1u<<D)-1);
  }
}
template<unsigned N,unsigned D> void field_fixed(const uint16_t*x,uint16_t*y,size_t rows,const uint16_t*tab){
  for(size_t i=0;i<rows;i++){
    for(unsigned k=0;k<N;k++){
      uint16_t u=0;
      for(unsigned j=0;j<N;j++)u^=tab[((k*N+j)<<D)+x[i*N+j]];
      y[i*N+k]=u;
    }
  }
}
#define DISPATCH(name) \
 if(n==2&&d==3)name<2,3>(x,y,rows,tab);else if(n==2&&d==4)name<2,4>(x,y,rows,tab);else if(n==2&&d==6)name<2,6>(x,y,rows,tab);else if(n==2&&d==12)name<2,12>(x,y,rows,tab);else if(n==3&&d==3)name<3,3>(x,y,rows,tab);else if(n==3&&d==4)name<3,4>(x,y,rows,tab);else if(n==3&&d==6)name<3,6>(x,y,rows,tab);else if(n==3&&d==12)name<3,12>(x,y,rows,tab);else if(n==4&&d==3)name<4,3>(x,y,rows,tab);else if(n==4&&d==4)name<4,4>(x,y,rows,tab);else if(n==4&&d==6)name<4,6>(x,y,rows,tab);else if(n==4&&d==12)name<4,12>(x,y,rows,tab)
extern "C" void word_full(const uint16_t*x,uint16_t*y,size_t rows,unsigned n,unsigned d,const uint64_t*tab){DISPATCH(word_full_fixed);}
extern "C" void field_lut_fixed(const uint16_t*x,uint16_t*y,size_t rows,unsigned n,unsigned d,const uint16_t*tab){DISPATCH(field_fixed);}
template<unsigned N,unsigned D,unsigned B> void word_split_fixed(const uint16_t*x,uint16_t*y,size_t rows,const uint64_t*tab){
  constexpr unsigned K=(D+B-1)/B, P=1u<<B, mask=P-1;
  for(size_t i=0;i<rows;i++){
    uint64_t u=0;
    for(unsigned j=0;j<N;j++){
      unsigned w=x[i*N+j];
      for(unsigned k=0;k<K;k++)u^=tab[(j*K+k)*P+((w>>(k*B))&mask)];
    }
    for(unsigned j=0;j<N;j++)y[i*N+j]=(u>>(j*D))&((1u<<D)-1);
  }
}
template<unsigned N,unsigned D> void split_dispatch(const uint16_t*x,uint16_t*y,size_t rows,unsigned b,const uint64_t*tab){
  switch(b){case 2:word_split_fixed<N,D,2>(x,y,rows,tab);break; case 3:word_split_fixed<N,D,3>(x,y,rows,tab);break;case 4:word_split_fixed<N,D,4>(x,y,rows,tab);break;case 6:word_split_fixed<N,D,6>(x,y,rows,tab);break;}
}
#define DIN(N,D) if(n==N&&d==D){split_dispatch<N,D>(x,y,rows,b,tab);return;}
extern "C" void word_chunk_fixed(const uint16_t*x,uint16_t*y,size_t rows,unsigned n,unsigned d,unsigned b,const uint64_t*tab){
 DIN(2,3) DIN(2,4) DIN(2,6) DIN(2,12) DIN(3,3) DIN(3,4) DIN(3,6) DIN(3,12) DIN(4,3) DIN(4,4) DIN(4,6) DIN(4,12)
}
