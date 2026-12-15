"""Optional diagnostic: verify actual H.264 encoder initialization, not just listing."""
import shutil
import subprocess
import sys


def main():
    ffmpeg=shutil.which('ffmpeg')
    if not ffmpeg:
        print('FFmpeg nicht vorhanden – Hardware-Encoder nicht geprüft.')
        return
    encoders=('h264_qsv','h264_nvenc','h264_amf','h264_mf','libx264') if sys.platform=='win32' else ('h264_qsv','h264_nvenc','h264_vaapi','libx264')
    for name in encoders:
        cmd=[ffmpeg,'-hide_banner','-loglevel','error','-f','lavfi','-i','testsrc2=size=1280x720:rate=30','-frames:v','30','-c:v',name,'-f','null','-']
        try:
            if name=='h264_vaapi':
                cmd[1:1]=['-vaapi_device','/dev/dri/renderD128'];cmd[-5:-5]=['-vf','format=nv12,hwupload']
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
            print(name+': '+('30 Testframes kodiert' if result.returncode==0 else 'nicht verfügbar / Initialisierung fehlgeschlagen: '+result.stderr.strip().splitlines()[-1] if result.stderr.strip() else 'fehlgeschlagen'))
        except (OSError,subprocess.TimeoutExpired) as e: print(name+': '+str(e))

if __name__=='__main__':main()
