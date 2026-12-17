def remove_old_retreat_key(camera):
    """The prior torch scene keyed all three axes at 408, between the new 407 and 420 keys."""
    anim=camera.animation_data
    removed=0
    for layer in anim.action.layers:
        for strip in layer.strips:
            bag=strip.channelbag(anim.action_slot)
            if not bag:continue
            for curve in bag.fcurves:
                if curve.data_path!='location':continue
                for point in list(curve.keyframe_points):
                    if abs(point.co.x-408)<.001:
                        curve.keyframe_points.remove(point)
                        curve.update()
                        removed+=1
                        break
    return removed
