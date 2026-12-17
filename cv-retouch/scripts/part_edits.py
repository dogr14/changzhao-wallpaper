"""Compact, source-space selections with bounded local deformation and grading."""
import math

from retouch_core import (check, cv2, fields, grade, np, number, point, polygons,
                          semantic_mask, validate_moves)

TONES = ("ev","warmth","tint","contrast","highlights","shadows","saturation")
PARAMETERS = {"enabled","width","length","angle","color","opacity","feather",
              "moves","protect","exclude"}


def validate_parts(recipe,source):
    parts,edits = recipe["parts"],recipe["edits"]
    check(isinstance(parts,dict) and parts,"parts: expected non-empty object")
    check(isinstance(edits,dict) and edits.keys()<=parts.keys(),"edits: unknown selection")
    for name,part in parts.items():
        fields(part,("rect","angle","semantic_mask"),name)
        box = part["rect"]
        check(isinstance(box,list) and len(box)==4,name+".rect: four coordinates required")
        point(box[:2],name+".rect")
        point(box[2:],name+".rect")
        check(box[0]<box[2] and box[1]<box[3],name+": empty rectangle")
        check(semantic_mask(part).any(),name+": empty selection")
        number(part["angle"],-180,180,name+".angle")
        edit = edits.get(name,{})
        check(isinstance(edit,dict) and edit.keys()<=PARAMETERS,name+": unknown edit fields")
        check(type(edit.get("enabled",True)) is bool,name+".enabled: expected boolean")
        for key in ("width","length"):
            number(edit.get(key,0),-12,12,name+"."+key)
        number(edit.get("angle",0),-180,180,name+".angle")
        number(edit.get("opacity",1),0,1,name+".opacity")
        number(edit.get("feather",0),0,.1,name+".feather")
        colors = edit.get("color",{})
        check(isinstance(colors,dict) and colors.keys()<=set(TONES),name+": invalid color fields")
        for key,value in colors.items():
            limit = 3 if key=="ev" else 100
            number(value,-limit,limit,name+".color."+key)
        for key in ("protect","exclude"):
            polygons(edit.get(key,[]),name+"."+key)
        validate_moves(edit.get("moves",[]),source,name+".moves")


def crop_stencil(shape, polygons, offset, extent):
    result = np.zeros(shape,np.uint8)
    for polygon in polygons:
        vertices = np.rint(np.array(polygon)*extent-offset).astype(np.int32)
        cv2.fillPoly(result,[vertices],255)
    return result


class Part:
    """Keep each mask and transition band within a local rectangular patch."""

    def __init__(self,shape,part,edit):
        h,w = shape
        extent = np.array([w-1,h-1])
        lo,hi = np.rint(np.reshape(part["rect"],(2,2))*extent).astype(int)
        selection = cv2.resize(semantic_mask(part),tuple(hi-lo+1),interpolation=cv2.INTER_LINEAR)
        x,y,bw,bh = cv2.boundingRect(selection)
        check(bw*bh>0,"selection too small at this resolution")
        self.center = lo+[x+(bw-1)/2,y+(bh-1)/2]
        angle = math.radians(edit.get("angle",part["angle"]))
        cos,sin = math.cos(angle),math.sin(angle)
        axes = np.array([[cos,-sin],[sin,cos]])
        factors = np.array([edit.get("width",0),edit.get("length",0)])/100
        # Inverse of a local scale in the selected part's own frame.
        self.matrix = (axes @ np.diag(1/(1+factors)-1) @ axes.T).astype(np.float32)
        self.moves = []
        # Project the crop's extent onto the width/length axes, so a width
        # tweak on a long finger has a narrow transition around its outline.
        span = np.array([bw,bh]) @ np.abs(axes)
        distance = .5*np.linalg.norm(span*factors)
        for move in edit.get("moves",[]):
            end = np.array(move["end"])*extent
            delta = end-np.array(move["start"])*extent
            self.moves.append((end,delta,move["radius"]*min(shape)))
            distance += np.linalg.norm(delta)
        self.warp = distance>0
        self.colors = {key:edit.get("color",{}).get(key,0) for key in TONES}
        self.opacity = edit.get("opacity",1)
        self.tone = self.opacity>0 and any(self.colors.values())
        feather = round(edit.get("feather",.002)*min(shape))
        margin = max(4,math.ceil(distance*4)+2)
        self.lo = np.maximum(lo+[x,y]-margin,0)
        self.hi = np.minimum(lo+[x+bw,y+bh]+margin,[w,h])
        local = np.zeros(tuple((self.hi-self.lo)[::-1]),np.uint8)
        left,top = lo+[x,y]-self.lo
        local[top:top+bh,left:left+bw] = selection[y:y+bh,x:x+bw]
        guard = crop_stencil(local.shape,edit.get("protect",[]),self.lo,extent)
        if self.warp:
            outside = cv2.distanceTransform(255-(local>127).astype(np.uint8)*255,cv2.DIST_L2,5)
            t = np.clip(1-outside/(margin-1),0,1)
            self.support = t*t*(3-2*t)
            if guard.any():
                self.support *= np.minimum(1,cv2.distanceTransform(255-guard,cv2.DIST_L2,5)/margin)
        if edit.get("exclude"):
            local[crop_stencil(local.shape,edit["exclude"],self.lo,extent)>0] = 0
        local[guard>0] = 0
        if feather:
            alpha = np.minimum(1,cv2.distanceTransform(local,cv2.DIST_L2,5)/feather)
            local = np.rint(local*alpha).astype(np.uint8)
        self.mask = local

    def overlaps(self,a,b,width,height):
        return (a<self.hi[0] and b<self.hi[1] and
                a+width>self.lo[0] and b+height>self.lo[1])

    def weights(self,plane,xx,yy):
        return cv2.remap(plane,xx-float(self.lo[0]),yy-float(self.lo[1]),cv2.INTER_LINEAR)

    def displace(self,xx,yy,lock_weight):
        support = self.weights(self.support,xx,yy)*lock_weight
        if not support.any():
            return
        for end,delta,radius in reversed(self.moves):
            r2 = (xx-float(end[0]))**2+(yy-float(end[1]))**2
            falloff = np.maximum(0,1-r2/float(radius**2))**2
            xx -= float(delta[0])*falloff*support
            yy -= float(delta[1])*falloff*support
        dx,dy = xx-float(self.center[0]),yy-float(self.center[1])
        xx += (self.matrix[0,0]*dx+self.matrix[0,1]*dy)*support
        yy += (self.matrix[1,0]*dx+self.matrix[1,1]*dy)*support

    def apply_color(self,block,xx,yy,locked,grid):
        if not self.tone and grid is None:
            return
        alpha = self.weights(self.mask,xx,yy)
        if locked is not None:
            alpha[locked!=0] = 0
        if block.shape[2]==4:
            alpha[block[:,:,3]==0] = 0
        if grid is not None:
            grid[:,:,1] = np.maximum(grid[:,:,1],alpha)
        if self.tone and alpha.any():
            original = block[:,:,:3]
            adjusted = original.copy()
            grade(adjusted,self.colors)
            mix = alpha[:,:,None].astype(np.float32)*(self.opacity/255)
            original[:] = np.rint(original+(adjusted.astype(np.float32)-original)*mix)


def active_parts(recipe,shape,debug):
    result = []
    for name,data in recipe.get("parts",{}).items():
        edit = recipe["edits"].get(name,{})
        if edit.get("enabled",True) and (debug or edit.get("moves") or edit.get("width")
                                        or edit.get("length") or any(edit.get("color",{}).values())):
            result.append(Part(shape,data,edit))
    return result
