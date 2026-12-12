"""v5b.grade, copied verbatim so scripts can use the film's print without importing the renderer."""
import numpy as np,cv2 as cv
def grade(img,soften=True):
    """Common print: soft highlight shoulder, chroma soft-clip, a little less AI micro-contrast."""
    lab=cv.cvtColor(np.ascontiguousarray(img,np.float32),cv.COLOR_RGB2Lab)
    L=lab[...,0]/100;L=np.where(L>.80,.80+.20*np.tanh((L-.80)/.20),L);lab[...,0]=L*100
    C=np.hypot(lab[...,1],lab[...,2]);Cm=86.
    f=np.where(C>1e-3,Cm*np.tanh(C*.97/Cm)/np.maximum(C,1e-3),1.).astype(np.float32)
    lab[...,1]*=f;lab[...,2]*=f
    out=cv.cvtColor(lab,cv.COLOR_Lab2RGB)
    if soften:out=.6*out+.4*cv.GaussianBlur(out,(0,0),.85)
    return np.clip(out,0,1)
