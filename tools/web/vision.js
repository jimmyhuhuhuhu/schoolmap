'use strict';
const PI=Math.PI,twopi=2*PI, F=Float32Array;
function blur(a,w,h,s){
 const r=Math.round(3.5*s),k=new F(r+1),b=new F(a.length),out=new F(a.length);
 let sum=0;for(let i=0;i<=r;i++){k[i]=Math.exp(-i*i/(2*s*s));sum+=k[i]*(i?2:1)}
 for(let i=0;i<=r;i++) k[i]/=sum;
 for(let y=0,p=0;y<h;y++)for(let x=0;x<w;x++,p++){
  let t=k[0]*a[p];for(let j=1;j<=r;j++)t+=k[j]*(a[p-Math.min(x,j)]+a[p+Math.min(w-1-x,j)]);b[p]=t;
 }
 for(let y=0,p=0;y<h;y++)for(let x=0;x<w;x++,p++){
  let t=k[0]*b[p];for(let j=1;j<=r;j++)t+=k[j]*(b[p-Math.min(y,j)*w]+b[p+Math.min(h-1-y,j)*w]);out[p]=t;
 }
 return out;
}
function resize2(a,w,h){
 const b=new F(w*h*4);
 for(let y=0;y<h*2;y++){
  const sy=y*.5-.25,y0=Math.floor(sy),dy=sy-y0,p0=w*Math.max(0,y0),p1=w*Math.min(h-1,y0+1);
  for(let x=0;x<w*2;x++){
   const sx=x*.5-.25,x0=Math.floor(sx),dx=sx-x0,i=Math.max(0,x0),j=Math.min(w-1,x0+1);
   b[y*2*w+x]=(1-dy)*(a[p0+i]*(1-dx)+a[p0+j]*dx)+dy*(a[p1+i]*(1-dx)+a[p1+j]*dx)
  }
 }
 return b;
}

// Difference-of-Gaussians extrema, subpixel localization and gradient orientations.
function sift(input,W,H){
 let w=W*2,h=H*2,a=blur(resize2(input,W,H),w,h,Math.sqrt(1.56)),pts=[];
 for(let factor=.5;Math.min(w,h)>22;factor*=2){
  const G=[a],D=[];
  for(let l=1;l<=5;l++){
   const t=blur(G[l-1],w,h,1.6*2**((l-1)/3)*Math.sqrt(2**(2/3)-1)),d=new F(t.length);
   for(let i=0;i<t.length;i++)d[i]=t[i]-G[l-1][i];G.push(t);D.push(d);
  }
  const seen=new Set();
  for(let layer=1;layer<=3;layer++){
   let m=D[layer];
   for(let y=5;y<h-5;y++) scan:for(let x=5;x<w-5;x++){
    let p=y*w+x,v=m[p];if(Math.abs(v)<=1)continue;
    for(let z=layer-1;z<=layer+1;z++)for(let t=p-w;t<=p+w;t+=w){
     let d=D[z];if(v>0?(d[t-1]>v||d[t]>v||d[t+1]>v):(d[t-1]<v||d[t]<v||d[t+1]<v))continue scan;
    }
    let l=layer,X=x,Y=y;
    for(let it=0;it<5;it++){
     p=Y*w+X;const d=D[l],u=D[l+1],b=D[l-1],val=d[p];
     const gx=(d[p+1]-d[p-1])/2,gy=(d[p+w]-d[p-w])/2,gz=(u[p]-b[p])/2;
     const A=d[p+1]+d[p-1]-2*val,B=d[p+w]+d[p-w]-2*val,C=u[p]+b[p]-2*val;
     const E=(d[p+w+1]-d[p+w-1]-d[p-w+1]+d[p-w-1])/4,I=(u[p+1]-u[p-1]-b[p+1]+b[p-1])/4,J=(u[p+w]-u[p-w]-b[p+w]+b[p-w])/4;
     const aa=B*C-J*J,ab=J*I-E*C,ac=E*J-B*I,bb=A*C-I*I,bc=I*E-A*J,cc=A*B-E*E,det=A*aa+E*ab+I*ac;
     if(Math.abs(det)<1e-9)break;
     const dx=-(aa*gx+ab*gy+ac*gz)/det,dy=-(ab*gx+bb*gy+bc*gz)/det,dz=-(ac*gx+bc*gy+cc*gz)/det;
     if(Math.max(Math.abs(dx),Math.abs(dy),Math.abs(dz))<.5){
      const val2=Math.abs(val+.5*(gx*dx+gy*dy+gz*dz));
      if(val2<1.53||cc<=0||(A+B)**2*12>=169*cc||seen.has(l*w*h+p))break;
      seen.add(l*w*h+p);
      const s=1.6*2**((l+dz)/3),r=Math.round(s*4.5),img=G[l],hist=new F(36),sm=new F(36);
      for(let j=Math.max(1-Y,-r);j<=Math.min(h-2-Y,r);j++)for(let i=Math.max(1-X,-r);i<=Math.min(w-2-X,r);i++){
       const q=p+j*w+i,tx=img[q+1]-img[q-1],ty=img[q-w]-img[q+w];
       hist[(Math.round(Math.atan2(ty,tx)*36/twopi)+36)%36]+=Math.sqrt(tx*tx+ty*ty)*Math.exp(-(i*i+j*j)/(4.5*s*s))
      }
      let max=0;
      for(let k=0;k<36;k++){sm[k]=6*hist[k]+4*(hist[(k+1)%36]+hist[(k+35)%36])+hist[(k+2)%36]+hist[(k+34)%36];max=Math.max(max,sm[k])}
      for(let k=0;k<36;k++){
       const m1=sm[(k+35)%36],m2=sm[k],m3=sm[(k+1)%36];
       if(m2>=.8*max&&m2>m1&&m2>m3)pts.push({x:(X+dx)*factor+.5,y:(Y+dy)*factor+.5,p,w,h,s,angle:(k+.5*(m1-m3)/(m1-2*m2+m3))*twopi/36,val:val2,img});
      }
      break;
     }
     X+=Math.round(dx);Y+=Math.round(dy);l+=Math.round(dz);
     if(l<1||l>3||X<5||X>=w-5||Y<5||Y>=h-5)break;
    }
   }
  }
  let nw=w>>1,nh=h>>1;a=new F(nw*nh);
  for(let j=0;j<nh;j++)for(let i=0;i<nw;i++)a[j*nw+i]=G[3][j*w*2+i*2];w=nw;h=nh;
 }
 pts.sort((a,b)=>b.val-a.val);return pts.slice(0,1800)
}

// Rotate a 4 x 4 x 8 histogram into the dominant orientation, then apply RootSIFT.
function descriptor({p,w,h,s,angle,img}){
 const d=new F(128),cs=Math.cos(angle)/(3*s),sn=Math.sin(angle)/(3*s),r=Math.round(3*s*3.535534),X=p%w,Y=(p-X)/w;
 for(let j=Math.max(1-Y,-r);j<=Math.min(h-2-Y,r);j++)for(let i=Math.max(1-X,-r);i<=Math.min(w-2-X,r);i++){
  const xx=i*cs-j*sn,yy=i*sn+j*cs,x=xx+1.5,y=yy+1.5;
  if(x<=-1||x>=4||y<=-1||y>=4)continue;
  const q=p+j*w+i,tx=img[q+1]-img[q-1],ty=img[q-w]-img[q+w],mag=Math.sqrt(tx*tx+ty*ty)*Math.exp(-(xx*xx+yy*yy)/8);
  const o=(Math.atan2(ty,tx)-angle)*8/twopi+16,ix=Math.floor(x),iy=Math.floor(y),io=Math.floor(o),do1=o-io;
  for(let b=iy;b<=iy+1;b++)if(b>=0&&b<4)for(let a=ix;a<=ix+1;a++)if(a>=0&&a<4){
   const off=(4*b+a)*8,val=mag*(1-Math.abs(y-b))*(1-Math.abs(x-a));d[off+(io&7)]+=val*(1-do1);d[off+((io+1)&7)]+=val*do1;
  }
 }
 let norm=0;for(let i=0;i<128;i++)norm+=d[i]*d[i];let lim=.2*Math.sqrt(norm);norm=0;
 for(let i=0;i<128;i++){d[i]=Math.min(lim,d[i]);norm+=d[i]*d[i]}
 const scale=512/Math.sqrt(norm+1e-12);let sum=0;
 for(let i=0;i<128;i++){d[i]=Math.min(255,Math.round(d[i]*scale));sum+=d[i]}
 for(let i=0;i<128;i++)d[i]=512*Math.sqrt(d[i]/(sum+1e-9));return d
}
let tree,centers,xyz,desc;

// Packed little-endian map. Each node stores a start offset and a signed count. Negative counts are leaves.
function init(buffer){
 const [n,m]=new Uint32Array(buffer,0,2);
 tree=new Int32Array(buffer,8,n*2);centers=new Uint8Array(buffer,8+n*8,n*128);
 xyz=new F(buffer,8+n*136,m*3);desc=new Uint8Array(buffer,8+n*136+m*12,m*128)
}
function distance(a,b,p,cap){
 let d=0;
 for(let j=0;j<128;j+=16){
  for(let i=j;i<j+16;i++){const v=a[i]-b[p+i];d+=v*v}
  if(d>=cap)break;
 }
 return d
}

// Search six k-means branches per level and retain one query per 3D point.
function match(pts){
 let keep=new Map();
 for(const pt of pts){
  let d=descriptor(pt),top=[{id:0,cost:0}],a=Infinity,b=Infinity,id=-1;
  while(top.length){
   const next=[];
   for(const t of top){
    const p=tree[2*t.id],len=tree[2*t.id+1];
    if(len<0){
     for(let j=p;j<p-len;j++){
      const v=distance(d,desc,j*128,b);
      if(v<a){b=a;a=v;id=j}else if(v<b)b=v;
     }
    }else{
     for(let j=p;j<p+len;j++)next.push({id:j,cost:distance(d,centers,j*128,Infinity)})
    }
   }
   next.sort((a,b)=>a.cost-b.cost);top=next.slice(0,6)
  }
  if(a<.78*.78*b&&(!keep.has(id)||keep.get(id).a>a))keep.set(id,{x:pt.x,y:pt.y,X:Array.from(xyz.subarray(id*3,id*3+3)),a,ratio:a/b});
 }
 return [...keep.values()].sort((a,b)=>a.ratio-b.ratio)
}
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul=(a,s)=>[a[0]*s,a[1]*s,a[2]*s],unit=a=>mul(a,1/Math.sqrt(dot(a,a))),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function basis(x,y){
 let e=unit(x),g=unit(cross(x,y));return [e,cross(g,e),g]
}

// Solve for two positive depth ratios using ray cosines and known 3D distances.
function p3p(P,Q,S,callback){
 const x=sub(Q.X,P.X),y=sub(S.X,P.X),z=sub(S.X,Q.X),ab=dot(x,x),ac=dot(y,y),bc=dot(z,z);
 if(ab<1e-5||ac<1e-5||bc<1e-5||dot(x,y)**2>.998*ab*ac)return;
 const W=basis(x,y),A=P.ray,B=Q.ray,C=S.ray,a=dot(A,B),b=dot(A,C),c=dot(B,C),r=ac/ab,s=bc/ab;
 if(Math.max(a,b,c)>.9999999)return;
 let last=[];
 for(const [U,V] of [[1,1],[.72,1.28],[1.32,.72],[.65,.65],[1.4,1.4],[1,.48],[.48,1]]){
  let u=U,v=V;
  for(let n=0;n<14;n++){
   const d=1+u*u-2*a*u,g=1+v*v-2*b*v-r*d,h=u*u+v*v-2*c*u*v-s*d;
   if(Math.abs(g)+Math.abs(h)<1e-9){
    if(!(u>0&&v>0&&d>1e-8)||last.some(k=>Math.abs(k-u)<1e-5))break;
    last.push(u);
    const j=Math.sqrt(ab/d),M=mul(A,j),T=basis(sub(mul(B,u*j),M),sub(mul(C,v*j),M));
    let R=[];
    for(let i=0;i<3;i++){
     const row=[0,1,2].map(l=>W[0][l]*T[0][i]+W[1][l]*T[1][i]+W[2][l]*T[2][i]);
     row.push(M[i]-dot(row,P.X));R.push(row)
    }
    callback(R);break
   }
   const i=-r*(u-a),j=v-b,k=u-c*v-s*(u-a),l=v-c*u,det=2*(i*l-j*k);
   if(Math.abs(det)<1e-12)break;
   u-=(g*l-j*h)/det;v-=(i*h-g*k)/det;
   if(u<-.5||v<-.5||u>25||v>25)break;
  }
 }
}
function solve(A){
 for(let i=0;i<6;i++){
  let p=i;for(let j=i+1;j<6;j++)if(Math.abs(A[j][i])>Math.abs(A[p][i]))p=j;
  if(Math.abs(A[p][i])<1e-10)return null;
  [A[p],A[i]]=[A[i],A[p]];
  const z=A[i][i];for(let k=i;k<=6;k++)A[i][k]/=z;
  for(let j=0;j<6;j++)if(j!==i){
   const t=A[j][i];for(let k=i;k<=6;k++)A[j][k]-=A[i][k]*t;
  }
 }
 return A.map(r=>r[6])
}

// Gauss-Newton updates of a world-to-camera pose with orthonormalization.
function refine(R,points,f){
 for(let it=0;it<15;it++){
  const A=Array.from({length:6},()=>new Float64Array(7));
  for(const p of points){
   const z=dot(R[2],p.X)+R[2][3],x=(dot(R[0],p.X)+R[0][3])/z,y=(dot(R[1],p.X)+R[1][3])/z;
   const rows=[[1/z,0,-x/z,-x*y,1+x*x,-y,p.u/f-x],[0,1/z,-y/z,-1-y*y,x*y,x,p.v/f-y]];
   for(const row of rows)for(let j=0;j<6;j++)for(let k=0;k<7;k++)A[j][k]+=row[j]*row[k];
  }
  const d=solve(A);if(!d||Math.hypot(...d)>3)break;
  const [x,y,z,a,b,c]=d;
  for(let k=0;k<4;k++){
   const u=R[0][k],v=R[1][k],w=R[2][k];
   R[0][k]+=b*w-c*v;R[1][k]+=c*u-a*w;R[2][k]+=a*v-b*u;
  }
  const rot=basis(R[0],R[1]);R=rot.map((r,j)=>[...r,R[j][3]+d[j]]);
  if(Math.hypot(...d)<1e-7)break
 }
 return R
}
function area(pts){
 let s=pts.slice().sort((a,b)=>a.x-b.x||a.y-b.y),poly=[];
 for(let k=0;k<2;k++){
  let t=poly.length;
  for(let p of s){
   while(poly.length>=t+2){
    let a=poly[poly.length-2],b=poly[poly.length-1];
    if((b.x-a.x)*(p.y-a.y)>(b.y-a.y)*(p.x-a.x))break;
    poly.pop()
   }
   poly.push(p)
  }
  poly.pop();s.reverse()
 }
 return Math.abs(poly.reduce((v,p,i)=>{let q=poly[(i+1)%poly.length];return v+p.x*q.y-q.x*p.y},0))/2
}

// Deterministic consensus sampling, geometric validation and a corridor plausibility check.
function locate(matches,w,h,f){
 let seed=24,best=0,pose,ins=[];
 const rnd=n=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296*n)|0;
 const fail=(reason,more={})=>({ok:false,reason,matches:matches.length,inliers:ins.length,...more});
 if(matches.length<18)return fail('few');
 for(let p of matches){p.u=p.x-w/2;p.v=p.y-h/2;p.ray=unit([p.u,p.v,f])}
 function score(R,update){
  let s=0;
  for(const p of matches){
   const z=dot(R[2],p.X)+R[2][3];if(z<=0)continue;
   const dx=(dot(R[0],p.X)+R[0][3])*f/z-p.u,dy=(dot(R[1],p.X)+R[1][3])*f/z-p.v,e=dx*dx+dy*dy;
   if(e<9){s+=1-e/12;if(update){ins.push(p);p.err=Math.sqrt(e)}}
  }
  return s
 }
 const check=R=>{const s=score(R,false);if(s>best){best=s;pose=R}};
 for(let t=0;t<1200;t++){
  let n=Math.min(matches.length,12+Math.floor(t/3));
  const a=rnd(n),b=rnd(n),c=rnd(n);
  if(a!==b&&b!==c&&a!==c)p3p(matches[a],matches[b],matches[c],check);
  if(t>=150&&best>.5*matches.length)break;
 }
 if(!pose)return fail('geometry');
 score(pose,true);
 if(ins.length<18)return fail('geometry');
 for(let i=0;i<3;i++){pose=refine(pose,ins,f);ins=[];score(pose,true);if(ins.length<18)return fail('geometry')}
 let coverage=area(ins)/(w*h),ratio=ins.length/matches.length;
 if(ratio<.30||coverage<.05)return fail('weak',{coverage,ratio});
 const t=pose.map(r=>r[3]),pos=[0,1,2].map(k=>-dot(t,pose.map(r=>r[k]))),[x,y,z]=pos;
 const corners=[[0,0],[36.75,0],[35.97,11.52],[.25,11.78]];
 let dist=Infinity,edge=0;
 for(let i=0;i<4;i++){
  let [a,b]=corners[i],[c,d]=corners[(i+1)%4],u=c-a,v=d-b,k=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v))),D=Math.hypot(x-a-u*k,y-b-v*k);
  if(D<dist){edge=i;dist=D}
 }
 if(!Number.isFinite(x+y+z)||dist>3.2||Math.abs(z)>2.5)return fail('outside',{coverage,ratio});
 return {ok:true,x,y,z,edge,dir:pose[2].slice(0,2),matches:matches.length,inliers:ins.length,coverage,ratio,err:ins.map(p=>p.err).sort((a,b)=>a-b)[ins.length>>1],points:ins.map(p=>[p.x/w,p.y/h])}
}
function run(img,w,h,f){
 let pts=sift(img,w,h);
 const matches=match(pts);
 let r=locate(matches,w,h,f);
 return {...r,features:pts.length};
}
