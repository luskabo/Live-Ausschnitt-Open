package de.liveausschnitt.secure;
import android.content.Context;
import android.graphics.*;
import android.view.*;

final class ZoomView extends View {
    private Bitmap frame;
    private float zoom=1, dx=0, dy=0, lastX,lastY;
    private boolean moved;
    private int pointer=-1;
    private final Paint paint=new Paint(Paint.FILTER_BITMAP_FLAG);
    private final ScaleGestureDetector scale;
    private final GestureDetector taps;
    ZoomView(Context c,Runnable toggle){
        super(c);
        scale=new ScaleGestureDetector(c,new ScaleGestureDetector.SimpleOnScaleGestureListener(){
            @Override public boolean onScale(ScaleGestureDetector d){
                float old=zoom;zoom=Math.max(1,Math.min(8,zoom*d.getScaleFactor()));
                float fx=d.getFocusX()-getWidth()/2f,fy=d.getFocusY()-getHeight()/2f;
                dx=fx-(fx-dx)*zoom/old;dy=fy-(fy-dy)*zoom/old;
                constrain();invalidate();return true;
            }
        });
        taps=new GestureDetector(c,new GestureDetector.SimpleOnGestureListener(){
            @Override public boolean onDown(MotionEvent e){return true;}
            @Override public boolean onSingleTapConfirmed(MotionEvent e){if(!moved)toggle.run();return true;}
            @Override public boolean onDoubleTap(MotionEvent e){resetZoom();return true;}
        });
        scale.setQuickScaleEnabled(false);
    }
    void resetZoom(){zoom=1;dx=dy=0;invalidate();}
    void setFrame(Bitmap b){
        Bitmap old=frame;
        if(old!=null && b!=null && (old.getWidth()!=b.getWidth() || old.getHeight()!=b.getHeight())){
            float a=(float)old.getWidth()/old.getHeight(), n=(float)b.getWidth()/b.getHeight();
            if(Math.abs(a-n)>0.02)resetZoom();
        }
        frame=b;constrain();invalidate();
    }
    private float base(){return frame==null?1:Math.min((float)getWidth()/frame.getWidth(),(float)getHeight()/frame.getHeight());}
    private void constrain(){
        if(frame==null)return;
        float w=frame.getWidth()*base()*zoom,h=frame.getHeight()*base()*zoom;
        float x=Math.max(0,(w-getWidth())/2),y=Math.max(0,(h-getHeight())/2);
        dx=Math.max(-x,Math.min(x,dx));dy=Math.max(-y,Math.min(y,dy));
    }
    @Override protected void onSizeChanged(int w,int h,int ow,int oh){super.onSizeChanged(w,h,ow,oh);constrain();}
    @Override protected void onDraw(Canvas c){
        c.drawColor(Color.BLACK);
        if(frame==null||frame.isRecycled())return;
        float w=frame.getWidth()*base()*zoom,h=frame.getHeight()*base()*zoom;
        float x=(getWidth()-w)/2+dx,y=(getHeight()-h)/2+dy;
        c.drawBitmap(frame,null,new RectF(x,y,x+w,y+h),paint);
    }
    @Override public boolean onTouchEvent(MotionEvent e){
        scale.onTouchEvent(e);taps.onTouchEvent(e);
        int action=e.getActionMasked();
        if(action==MotionEvent.ACTION_DOWN){pointer=e.getPointerId(0);lastX=e.getX();lastY=e.getY();moved=false;}
        else if(action==MotionEvent.ACTION_POINTER_DOWN){moved=true;pointer=-1;}
        else if(action==MotionEvent.ACTION_MOVE&&!scale.isInProgress()&&e.getPointerCount()==1){
            float x=e.getX(),y=e.getY();
            if(pointer==e.getPointerId(0)){float a=x-lastX,b=y-lastY;if(Math.abs(a)+Math.abs(b)>2)moved=true;if(zoom>1){dx+=a;dy+=b;constrain();invalidate();}}
            pointer=e.getPointerId(0);lastX=x;lastY=y;
        }else if(action==MotionEvent.ACTION_POINTER_UP){pointer=-1;}
        return true;
    }
}
