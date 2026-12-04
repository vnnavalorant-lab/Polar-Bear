"""Gera a versão BEBÊ do urso (malhas .bin + texturas) a partir dos assets do urso adulto.

Uso (na raiz do projeto):   python3 tools/make_baby.py [pasta_assets]
  pasta_assets = src/main/resources/assets/memebear   (padrão; lê os adultos e grava os *_baby*)

O que faz:
  - corpo e patas a 2/3 do tamanho (escala em torno dos pés, y = 0);
  - cabeça escalada à parte (HEAD_RATIO x a escala do corpo), um pouco mais larga e com focinho mais curto;
  - cabeça endireitada (o modelo quadrúpede original tem o rosto virado ~6 graus);
  - pivôs dos ossos recalculados, então as animações de MemeBearModel funcionam sem mudança;
  - olhos GRANDES pintados na textura, na frente do rosto (no original eram pontinhos nas orelhas), com
    dois brilhos; os pontinhos antigos são apagados.
Requer: numpy, pillow, scipy.
"""
import sys, os, struct
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

def read_mesh(path):
    d = open(path,'rb').read(); o = 0
    magic, nb = struct.unpack_from('>ii', d, o); o += 8
    assert magic == 0x4D425232
    piv = np.array(struct.unpack_from('>%df' % (nb*3), d, o)).reshape(nb,3); o += nb*12
    nv, = struct.unpack_from('>i', d, o); o += 4
    dt = np.dtype([('p','>f4',3),('n','>f4',3),('b','i1',4),('w','>f4',4)])
    vs = np.frombuffer(d, dt, nv, o); o += nv*dt.itemsize
    pos = vs['p'].astype(np.float64); nrm = vs['n'].astype(np.float64)
    bidx = vs['b'].copy(); w = vs['w'].astype(np.float64)
    nc, = struct.unpack_from('>i', d, o); o += 4
    dc = np.dtype([('v','>i4'),('u','>f4'),('t','>f4')])
    cs = np.frombuffer(d, dc, nc, o); o += nc*dc.itemsize
    cv = cs['v'].astype(np.int64); cuv = np.stack([cs['u'], cs['t']], 1).astype(np.float64)
    nq, = struct.unpack_from('>i', d, o); o += 4
    q = np.frombuffer(d, '>i4', nq*4, o).reshape(nq,4).astype(np.int64); o += nq*16
    assert o == len(d), (o, len(d))
    return dict(piv=piv,pos=pos,nrm=nrm,bidx=bidx,w=w,cv=cv,cuv=cuv,quads=q)

def write_mesh(path, m):
    out = bytearray()
    out += struct.pack('>ii', 0x4D425232, len(m['piv']))
    out += np.asarray(m['piv'], '>f4').tobytes()
    nv = len(m['pos']); out += struct.pack('>i', nv)
    dt = np.dtype([('p','>f4',3),('n','>f4',3),('b','i1',4),('w','>f4',4)])
    a = np.zeros(nv, dt); a['p']=m['pos']; a['n']=m['nrm']; a['b']=m['bidx']; a['w']=m['w']
    out += a.tobytes()
    nc = len(m['cv']); out += struct.pack('>i', nc)
    dc = np.dtype([('v','>i4'),('u','>f4'),('t','>f4')])
    c = np.zeros(nc, dc); c['v']=m['cv']; c['u']=m['cuv'][:,0]; c['t']=m['cuv'][:,1]
    out += c.tobytes()
    out += struct.pack('>i', len(m['quads'])) + np.asarray(m['quads'], '>i4').tobytes()
    open(path,'wb').write(out)


B = 'src/main/resources/assets/memebear/'

# ---------------- parâmetros ----------------
SB = 2/3            # escala do corpo (1/3 menor)
HEAD_RATIO = 1.40   # cabeça = 1.40x o corpo em escala -> "um pouco maior"
SH = SB*HEAD_RATIO
HEAD_ANISO = np.array([1.10, 1.02, 0.95])
MUZZLE_K = 0.78      # encurta o focinho (a partir do plano dos olhos)   # cabeça um pouco mais redonda (focinho mais curto)
EYES_ON = os.environ.get('EYES_ON','ears')   # 'ears' = nas orelhas (como no original) | 'face'
# deslocamento (inward, y, z) do olho dentro da orelha, em unidades originais (o quadrúpede tem a orelha em quina fina)
EAR_SHIFT = {'sit': (0,0,0), 'walk': (0.035,-0.04,0.05)}
KEY=[None]
EYE_DROP = float(os.environ.get('EYE_DROP',0.0))
EYE_R = float(os.environ.get('EYE_R', 0.044))  # raio do olho (blocos) já no tamanho bebê

def smooth(e0,e1,x):
    t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)

def head_weight(m, hb=1):
    return (m['w']*(m['bidx']==hb)).sum(1)

def texel_map(m, shape, mode):
    """para cada texel pintável: (row, col, pos3d) usando a malha m"""
    H,W=shape[:2]; P=m['pos']; cv=m['cv']; cuv=m['cuv']
    rows=[];cols=[];pts=[]
    if mode=='cells':
        S,off=8,0.5
        jj,ii=np.meshgrid(np.arange(S),np.arange(S),indexing='ij'); ii=ii.ravel(); jj=jj.ravel()
        l1=np.clip((ii+0.5-off)/(S-2*off),0,1); l2=np.clip((jj+0.5-off)/(S-2*off),0,1)
        l0=np.clip(1-l1-l2,0,1); s=l0+l1+l2; l0/=s; l1/=s; l2/=s
        for q in m['quads']:
            c0,c1,c2=q[0],q[1],q[2]
            cx=int(round(cuv[c0,0]*W-off)); cy=int(round(cuv[c0,1]*H-off))
            v0,v1,v2=P[cv[c0]],P[cv[c1]],P[cv[c2]]
            pts.append(l0[:,None]*v0+l1[:,None]*v1+l2[:,None]*v2)
            rows.append(cy+jj); cols.append(cx+ii)
    else:
        tris=[]
        for q in m['quads']:
            tris.append((q[0],q[1],q[2]))
            if q[2]!=q[3]: tris.append((q[0],q[2],q[3]))
        for a,b,c in tris:
            xs=cuv[[a,b,c],0]*W; ys=cuv[[a,b,c],1]*H
            x0=int(np.floor(xs.min()-1)); x1=int(np.ceil(xs.max()+1)); y0=int(np.floor(ys.min()-1)); y1=int(np.ceil(ys.max()+1))
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
            den=(ys[1]-ys[2])*(xs[0]-xs[2])+(xs[2]-xs[1])*(ys[0]-ys[2])
            if abs(den)<1e-9: continue
            l0=((ys[1]-ys[2])*(gx-xs[2])+(xs[2]-xs[1])*(gy-ys[2]))/den
            l1=((ys[2]-ys[0])*(gx-xs[2])+(xs[0]-xs[2])*(gy-ys[2]))/den
            l2=1-l0-l1
            mk=(l0>=-0.02)&(l1>=-0.02)&(l2>=-0.02)
            if not mk.any(): continue
            va,vb,vc=P[cv[a]],P[cv[b]],P[cv[c]]
            L0,L1,L2=np.clip(l0[mk],0,1),np.clip(l1[mk],0,1),np.clip(l2[mk],0,1); sm=L0+L1+L2
            L0,L1,L2=L0/sm,L1/sm,L2/sm
            pts.append(L0[:,None]*va+L1[:,None]*vb+L2[:,None]*vc)
            rows.append((gy[mk]-0.5).astype(int)); cols.append((gx[mk]-0.5).astype(int))
    rows=np.concatenate(rows); cols=np.concatenate(cols); pts=np.concatenate(pts)
    ok=(rows>=0)&(rows<H)&(cols>=0)&(cols<W)
    return rows[ok],cols[ok],pts[ok]

# face: recuo do olho a partir do nariz (ao longo da frente), altura acima do nariz, meia-distância entre os olhos (unidades originais)
CFG={
 'sit': dict(mesh='meme_polar_bear', mode='uv',    nose=np.array([-0.278,1.039,0.628]), midx=-0.235, back=0.15, up=0.050, half=0.105, zc=0.42),
 'walk':dict(mesh='meme_polar_bear_walk', mode='cells', nose=np.array([0.103,1.151,0.941]), midx=0.0, back=0.17, up=0.052, half=0.105, zc=0.66),
}

def find_eyes(m, tex, cfg):
    rows,cols,pts=texel_map(m,tex.shape,cfg['mode'])
    lum=tex[rows,cols].astype(float).mean(1)
    # cabeça = região em torno do pivô da cabeça; olhos = pontos bem escuros longe do nariz
    hp=m['piv'][1]
    near_head=(pts[:,1]>hp[1]) & (np.linalg.norm(pts-cfg['nose'],axis=1)>0.09) & (pts[:,2]>hp[2]-0.1)
    dk=(lum<70)&near_head
    eyes=[]
    for sgn in (-1,1):
        s=dk&(np.sign(pts[:,0]-cfg['midx'])==sgn)
        if s.sum()==0: continue
        eyes.append(pts[s].mean(0))
        print('   olho',sgn,'texels escuros',s.sum(),'centro',eyes[-1].round(3),'extensão',(pts[s].max(0)-pts[s].min(0)).round(3))
    return eyes

def ray_hit(m, origin, direction, hmask):
    P=m['pos']; tris=[]
    for q in m['quads']:
        tris.append((m['cv'][q[0]],m['cv'][q[1]],m['cv'][q[2]]))
        if q[2]!=q[3]: tris.append((m['cv'][q[0]],m['cv'][q[2]],m['cv'][q[3]]))
    T=np.array(tris); T=T[hmask[T].all(1)]
    v0,v1,v2=P[T[:,0]],P[T[:,1]],P[T[:,2]]
    e1=v1-v0; e2=v2-v0; pv=np.cross(direction,e2); det=(e1*pv).sum(1)
    ok=np.abs(det)>1e-12; inv=np.where(ok,1/np.where(ok,det,1),0)
    tv=origin-v0; u=(tv*pv).sum(1)*inv; qv=np.cross(tv,e1); v=(qv*direction).sum(1)*inv
    t=(e2*qv).sum(1)*inv
    hit=ok&(u>=0)&(v>=0)&(u+v<=1)&(t>0)
    if not hit.any(): return None
    return origin+direction*t[hit].min()

def rotY(p, ang, N):
    c,s_=np.cos(ang),np.sin(ang); q=np.asarray(p,float)-N
    x=q[...,0]*c+q[...,2]*s_; z=-q[...,0]*s_+q[...,2]*c
    return N+np.stack([x,q[...,1],z],-1)

def face_eyes(m, cfg, phi, N):
    """olhos simétricos em torno do nariz, sobre a superfície do rosto (cabeça já endireitada)"""
    mr=dict(m); mr['pos']=rotY(m['pos'],phi,N)
    hmask=head_weight(m)>0.5
    nose=rotY(cfg['nose'],phi,N)
    f=np.array([0,0,1.0]); r=np.array([1.0,0,0])
    out=[]
    for sgn in (-1,1):
        cand=nose-f*cfg['back']+np.array([0,cfg['up'],0])+sgn*r*cfg['half']
        hit=ray_hit(mr,cand+f*0.6,-f,hmask)
        print('   olho de rosto',sgn,'alvo',cand.round(3),'-> superfície',None if hit is None else hit.round(3))
        out.append(rotY(hit if hit is not None else cand,-phi,N))   # volta ao espaço original
    return out

def ear_eyes(m, eyes, phi, N, nose, drop=0.0):
    """olhos nas ORELHAS: exatamente onde estavam os pontinhos originais (já sobre a superfície)"""
    sh=np.array(EAR_SHIFT.get(KEY[0],(0,0,0)),float); mid=np.mean([e[0] for e in eyes])
    out=[]
    for e in eyes:
        inward=-np.sign(e[0]-mid)*sh[0]
        out.append(np.asarray(e,float)+np.array([inward,sh[1]-drop,sh[2]]))
    return out

def erase_old(mb,tex,cfg,nose_b,hp_b):
    """apaga todo ponto escuro da cabeça que não seja o nariz (os olhinhos antigos nas orelhas)"""
    from scipy.spatial import cKDTree
    rows,cols,pts=texel_map(mb,tex.shape,cfg['mode']); out=tex.astype(float)
    lum=out[rows,cols].mean(1)
    head=(pts[:,1]>hp_b[1])&(pts[:,2]>hp_b[2]-0.08)&(np.linalg.norm(pts-nose_b,axis=1)>0.075)
    core=head&(lum<75)
    if not core.any(): return
    tree=cKDTree(pts[core]); d,_=tree.query(pts)
    sel=head&(d<0.04)&(lum<228)
    fur_ok=head&(d>0.04)&(d<0.08)&(lum>150)
    fur=np.median(out[rows[fur_ok],cols[fur_ok]],axis=0)
    out[rows[sel],cols[sel]]=fur
    print('   apagados',int(sel.sum()),'texels; cor pelo',fur.round(0))
    tex[:]=np.clip(out,0,255).astype(np.uint8)

def make_baby(key):
    KEY[0]=key; cfg=CFG[key]; name=cfg['mesh']
    m=read_mesh(B+f'mesh/{name}.bin'); tex=np.asarray(Image.open(B+f'textures/entity/{name}.png').convert('RGB')).copy()
    print('==',key)
    eyes=find_eyes(m,tex,cfg)
    N=m['piv'][1].copy()                      # pivô da cabeça (base do pescoço)
    f0=cfg['nose']-np.mean(eyes,axis=0); PHI=-np.arctan2(f0[0],f0[2])   # endireita a cabeça (rosto olhando reto)
    print('   yaw do rosto original: %.1f graus'%np.degrees(-PHI))
    h=smooth(0.15,0.85,head_weight(m))[:,None]
    P=m['pos']
    body=SB*P
    Nn=SB*N
    def compress(p):
        q=np.array(p,float,copy=True); z=q[...,2]; zc=cfg['zc']
        q[...,2]=np.where(z>zc, zc+(z-zc)*MUZZLE_K, z); return q
    def headmap(p): return Nn+(rotY(compress(p),PHI,N)-N)*(SH*HEAD_ANISO)
    head=headmap(P)
    newP=(1-h)*body+h*head
    # normais: corrige a anisotropia na cabeça
    nrm=m['nrm'].copy(); inv=1.0/HEAD_ANISO
    nh=rotY(nrm+N,PHI,N)-N                      # gira as normais com a cabeça
    nh=nh*inv; nh/=np.linalg.norm(nh,axis=1,keepdims=True)+1e-12
    nrm=(1-h)*nrm+h*nh; nrm/=np.linalg.norm(nrm,axis=1,keepdims=True)+1e-12
    piv=m['piv']*SB; piv[1]=Nn
    mb=dict(m); mb['pos']=newP; mb['nrm']=nrm; mb['piv']=piv
    # olhos (centro no espaço bebê)
    tr=headmap
    old_b=[tr(e) for e in eyes]
    new_eyes=ear_eyes(m,eyes,PHI,N,cfg['nose'],EYE_DROP) if EYES_ON=='ears' else face_eyes(m,cfg,PHI,N)
    if EYES_ON=='ears':   # mesmo texel na malha original -> malha bebê (respeita o blend corpo/cabeça)
        _,_,po=texel_map(m,tex.shape,cfg['mode']); _,_,pb=texel_map(mb,tex.shape,cfg['mode'])
        new_b=[pb[np.argmin(np.linalg.norm(po-e,axis=1))] for e in new_eyes]
    else:
        new_b=[tr(e) for e in new_eyes]
    erase_old(mb,tex,cfg,tr(cfg['nose']),Nn)
    paint_eyes(mb,tex,cfg,new_b)
    return m,mb,tex

def paint_eyes(mb,tex,cfg,eyes):
    rows,cols,pts=texel_map(mb,tex.shape,cfg['mode'])
    R=EYE_R; out=tex.astype(float)
    # recolhe pontos de pele ao redor (cor do pelo) p/ apagar o pontinho antigo
    mid=np.mean([e[0] for e in eyes])
    for e in eyes:
        sx=np.sign(e[0]-mid) or 1.0
        dv=pts-e; d=np.sqrt(dv[:,0]**2+dv[:,2]**2+(dv[:,1]/1.12)**2)
        sel=d<R*1.35
        r_,c_,p_,d_=rows[sel],cols[sel],pts[sel],d[sel]
        # olho preto com borda suave
        a=1-smooth(R*0.86,R,d_)
        base=np.array([16,12,13.0]); 
        # leve tom marrom no fundo do olho (mais vivo)
        low=smooth(-R,R,-(p_[:,1]-e[1]))   # 0 em cima, 1 embaixo
        col=base[None]+low[:,None]*np.array([34,20,14.0])[None]
        cur=out[r_,c_]
        out[r_,c_]=cur*(1-a[:,None])+col*a[:,None]
        # brilho grande (canto superior, para o centro do rosto) e brilho pequeno (inferior)
        hl1=e+R*np.array([-sx*0.32,0.36,0.0]); hl2=e+R*np.array([sx*0.36,-0.38,0.0])
        for hc,hr in ((hl1,R*0.34),(hl2,R*0.17)):
            dd=np.linalg.norm(p_-hc,axis=1); aa=1-smooth(hr*0.7,hr,dd)
            out[r_,c_]=out[r_,c_]*(1-aa[:,None])+np.array([255,255,255.0])*aa[:,None]
    tex[:]=np.clip(out,0,255).astype(np.uint8)

if __name__ == '__main__':
    A = sys.argv[1] if len(sys.argv) > 1 else 'src/main/resources/assets/memebear'
    B = A.rstrip('/') + '/'
    globals()['B'] = B
    os.makedirs(B + 'mesh', exist_ok=True); os.makedirs(B + 'textures/entity', exist_ok=True)
    for key in ('sit', 'walk'):
        m, mb, tex = make_baby(key)
        nm = CFG[key]['mesh'].replace('meme_polar_bear', 'meme_polar_bear_baby')
        write_mesh(B + f'mesh/{nm}.bin', mb)
        Image.fromarray(tex).save(B + f'textures/entity/{nm}.png', optimize=True)
        print('  gravado', nm, 'bbox', mb['pos'].min(0).round(2), mb['pos'].max(0).round(2))
