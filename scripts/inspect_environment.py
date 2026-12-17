from pathlib import Path
import json, platform, shutil, subprocess, sys
import yaml
ROOT = Path(__file__).resolve().parents[1]

def run(*args):
    return subprocess.check_output(args, cwd=ROOT, encoding="utf8", errors="replace").strip()

def config():
    cfg = yaml.safe_load((ROOT/'config.yaml').read_text(encoding='utf8'))
    w,h = cfg['canvas']
    far,mid,near = cfg['depths']
    if not (far > mid > near > 0.1 and w > 0 and h > 0 and cfg['lens_mm'] > 0
            and cfg['frames'] >= 8 and cfg['frames'] % 4 == 0 and cfg['fps'] > 0 and cfg['travel'] > 0):
        raise ValueError('Invalid camera or loop settings')
    return cfg

if __name__ == '__main__':
    import imageio_ffmpeg
    probe = """import bpy,sys,json
devices=bpy.context.preferences.addons['cycles'].preferences.get_devices_for_type('OPTIX')
print('PROBE='+json.dumps([bpy.app.version_string,sys.version.split()[0],[(d.name,d.type) for d in devices]]))"""
    result = run(config()['blender'],'-b','--factory-startup','--python-exit-code','1','--python-expr',probe)
    data = dict(os=platform.platform(),python=sys.version,free_GiB=round(shutil.disk_usage(ROOT).free/2**30,2),
        blender_python_devices=json.loads(result.split('PROBE=')[1].splitlines()[0]),
        ffmpeg=imageio_ffmpeg.get_ffmpeg_version(),
        gpu=run('nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv'))
    report=json.dumps(data,indent=2)
    (ROOT/'logs/environment.json').write_text(report)
    print(report)
