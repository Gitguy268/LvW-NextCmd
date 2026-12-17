"""MLX forward pass for the 30M ranker. Input is a batch of 19 command feature IDs."""
import mlx.core as mx

def forward(w,ids,count):
    x=w['emb.weight'][ids]
    batch,t,d=x.shape
    rope=mx.arange(t)[:,None]*10000**(-mx.arange(32)[None,:]/32)
    def rotate(x):
        l,r=mx.split(x,2,axis=-1)
        return mx.concatenate([l*mx.cos(rope)-r*mx.sin(rope),r*mx.cos(rope)+l*mx.sin(rope)],-1)
    def norm(x,k): return mx.fast.rms_norm(x,w[k+'.weight'],1e-5)
    for i in range(11):
        p=f'blocks.{i}.'
        def linear(x,k):return x@w[p+k+'.weight'].T
        q,k,v=mx.split(linear(norm(x,p+'n1'),'qkv').reshape(batch,t,21,64).transpose(0,2,1,3),3,axis=1)
        y=mx.fast.scaled_dot_product_attention(rotate(q),rotate(k),v,scale=0.125,mask='causal')
        x=x+linear(y.transpose(0,2,1,3).reshape(batch,t,d),'o')
        a,b=mx.split(linear(norm(x,p+'n2'),'gate_up'),2,axis=-1)
        x=x+linear(a*mx.sigmoid(a)*b,'down')
    return norm(x[:,-1],'norm')@w['emb.weight'][300:300+count].T
