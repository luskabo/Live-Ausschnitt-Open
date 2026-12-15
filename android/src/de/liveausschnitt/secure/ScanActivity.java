package de.liveausschnitt.secure;

import android.app.Activity;
import android.content.Intent;
import android.graphics.SurfaceTexture;
import android.hardware.Camera;
import android.os.Bundle;
import android.view.TextureView;
import android.view.Gravity;
import android.widget.*;
import android.graphics.Color;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import java.util.Collections;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

@SuppressWarnings("deprecation")
public class ScanActivity extends Activity implements TextureView.SurfaceTextureListener {
    private Camera camera;
    private TextureView preview;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private final AtomicBoolean busy=new AtomicBoolean(), done=new AtomicBoolean();
    private boolean resumed;
    private long last;
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        FrameLayout root=new FrameLayout(this);
        preview=new TextureView(this);preview.setSurfaceTextureListener(this);
        root.addView(preview,new FrameLayout.LayoutParams(-1,-1));
        TextView hint=new TextView(this);hint.setText("QR-Code am eigenen PC scannen");hint.setTextColor(Color.WHITE);hint.setBackgroundColor(0xB0302820);hint.setGravity(Gravity.CENTER);hint.setPadding(16,24,16,24);
        root.addView(hint,new FrameLayout.LayoutParams(-1,-2,Gravity.TOP));
        Button close=new Button(this);close.setText("Abbrechen");close.setOnClickListener(v->finish());
        root.addView(close,new FrameLayout.LayoutParams(-1,-2,Gravity.BOTTOM));setContentView(root);
    }
    @Override protected void onResume(){super.onResume();resumed=true;if(preview.isAvailable())start(preview.getSurfaceTexture());}
    @Override protected void onPause(){resumed=false;release();super.onPause();}
    @Override protected void onDestroy(){done.set(true);release();worker.shutdownNow();super.onDestroy();}
    private void start(SurfaceTexture texture){
        if(!resumed||camera!=null||done.get())return;
        try{
            int id=-1;Camera.CameraInfo info=new Camera.CameraInfo();
            for(int i=0;i<Camera.getNumberOfCameras();i++){Camera.getCameraInfo(i,info);if(info.facing==Camera.CameraInfo.CAMERA_FACING_BACK){id=i;break;}}
            if(id<0)throw new IllegalStateException("Keine Rückkamera");
            camera=Camera.open(id);
            Camera.Parameters p=camera.getParameters();
            Camera.Size best=null;
            for(Camera.Size s:p.getSupportedPreviewSizes()){if(s.width<=1920&&s.height<=1080&&(best==null||s.width*s.height>best.width*best.height))best=s;}
            if(best!=null)p.setPreviewSize(best.width,best.height);
            p.setPreviewFormat(android.graphics.ImageFormat.NV21);
            if(p.getSupportedFocusModes()!=null&&p.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE))p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE);
            camera.setParameters(p);
            Camera.Size size=camera.getParameters().getPreviewSize();final int w=size.width,h=size.height;
            Camera.getCameraInfo(id,info);
            int rot=getWindowManager().getDefaultDisplay().getRotation();
            int deg=rot==1?90:rot==2?180:rot==3?270:0;
            camera.setDisplayOrientation((info.orientation-deg+360)%360);
            camera.setPreviewTexture(texture);
            camera.setPreviewCallback((data,c)->{
                long now=android.os.SystemClock.elapsedRealtime();
                if(done.get()||now-last<180||!busy.compareAndSet(false,true))return;
                last=now;byte[] luminance=java.util.Arrays.copyOf(data,w*h);
                try{worker.execute(()->{
                    try{
                        MultiFormatReader reader=new MultiFormatReader();
                        reader.setHints(Collections.singletonMap(DecodeHintType.POSSIBLE_FORMATS,Collections.singletonList(BarcodeFormat.QR_CODE)));
                        PlanarYUVLuminanceSource source=new PlanarYUVLuminanceSource(luminance,w,h,0,0,w,h,false);
                        String value=reader.decodeWithState(new BinaryBitmap(new HybridBinarizer(source))).getText();
                        new Pairing(value);
                        if(done.compareAndSet(false,true))runOnUiThread(()->{setResult(RESULT_OK,new Intent().putExtra("pairing",value));finish();});
                    }catch(Exception ignored){}finally{busy.set(false);}
                });}catch(java.util.concurrent.RejectedExecutionException e){busy.set(false);}
            });
            camera.startPreview();
        }catch(Exception e){release();Toast.makeText(this,"Kamera nicht verfügbar. Link manuell eingeben.",Toast.LENGTH_LONG).show();finish();}
    }
    private void release(){if(camera!=null){try{camera.setPreviewCallback(null);camera.stopPreview();}catch(Exception ignored){}camera.release();camera=null;}}
    @Override public void onSurfaceTextureAvailable(SurfaceTexture s,int w,int h){start(s);}
    @Override public void onSurfaceTextureSizeChanged(SurfaceTexture s,int w,int h){}
    @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture s){release();return true;}
    @Override public void onSurfaceTextureUpdated(SurfaceTexture s){}
}
