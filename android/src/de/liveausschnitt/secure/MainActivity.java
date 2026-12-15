package de.liveausschnitt.secure;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.widget.*;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.Proxy;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLException;

public class MainActivity extends Activity {
    private static final String LAN="android.permission.ACCESS_LOCAL_NETWORK";
    private static final String NEARBY="android.permission.NEARBY_WIFI_DEVICES";
    private static final String CAMERA="android.permission.CAMERA";
    private boolean permissionsOffered=false;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private volatile int generation;
    private volatile java.net.Socket activeSocket;
    private final ExecutorService decoder=Executors.newSingleThreadExecutor();
    private byte[] pendingJpeg;
    private int jpegGeneration;
    private boolean decoding;
    private SharedPreferences prefs;
    private Pairing pairing;
    private boolean foreground, streaming, dialogOpen, requesting;
    private ZoomView image;
    private TextView status;
    private LinearLayout tools;
    private long lastFrame;
    private final Runnable watchdog=new Runnable(){
        public void run(){
            if(streaming && SystemClock.elapsedRealtime()-lastFrame>3000){
                image.setFrame(null);
                status.setText("Keine aktuellen Bilder – warte auf den PC …");status.setVisibility(View.VISIBLE);
            }
            if(foreground)ui.postDelayed(this,500);
        }
    };
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        prefs=getSharedPreferences("local_pairing",MODE_PRIVATE);
        try{String saved=prefs.getString("pairing","");if(!saved.isEmpty())pairing=new Pairing(saved);}
        catch(Exception ignored){prefs.edit().remove("pairing").apply();}
        showViewer();
    }
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private Button button(String text,Runnable action){
        Button b=new Button(this);b.setText(text);b.setAllCaps(false);b.setOnClickListener(v->action.run());return b;
    }
    private void showViewer(){
        FrameLayout stage=new FrameLayout(this);stage.setBackgroundColor(Color.BLACK);
        image=new ZoomView(this,()->toggleTools());
        stage.addView(image,new FrameLayout.LayoutParams(-1,-1));
        status=new TextView(this);status.setTextColor(Color.WHITE);status.setGravity(Gravity.CENTER);status.setTextSize(17);status.setPadding(dp(18),dp(18),dp(18),dp(18));status.setText("PC koppeln");
        stage.addView(status,new FrameLayout.LayoutParams(-1,-2,Gravity.CENTER));
        tools=new LinearLayout(this);tools.setGravity(Gravity.CENTER);tools.setBackgroundColor(0xE0302820);
        tools.addView(button("QR",()->scan()));
        tools.addView(button("Link",()->prompt()));
        tools.addView(button("Vollbild",()->{tools.setVisibility(View.GONE);hideBars();}));
        tools.addView(button("Menü",()->new AlertDialog.Builder(this).setItems(new String[]{"Zoom zurücksetzen","Berechtigungen","Trennen","Codec-Diagnose","Version"},(d,i)->{if(i==0)image.resetZoom();if(i==1)openSettings();if(i==2){stopStream();pairing=null;prefs.edit().remove("pairing").apply();status.setText("Nicht gekoppelt");}if(i==3)showCodecInfo();if(i==4)showVersion();}).show()));
        stage.addView(tools,new FrameLayout.LayoutParams(-1,-2,Gravity.TOP));
        stage.setOnClickListener(v->toggleTools());
        if(Build.VERSION.SDK_INT>=30)stage.setOnApplyWindowInsetsListener((v,insets)->{
            android.graphics.Insets a=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
            tools.setPadding(a.left,a.top,a.right,0);return insets;
        });
        setContentView(stage);
    }
    private void showVersion(){
        String version;
        try{version=getPackageManager().getPackageInfo(getPackageName(),0).versionName;}
        catch(Exception e){version="unbekannt";}
        new AlertDialog.Builder(this).setTitle("Live-Ausschnitt").setMessage("Android "+version+"\n© 2026 Lukas Bofinger · GPLv3").setPositiveButton("OK",null).show();
    }
    private void showCodecInfo(){
        StringBuilder text=new StringBuilder("Aktuelle Übertragung: JPEG.\nH.264-Decoder dieses Geräts:\n");
        try{
            for(android.media.MediaCodecInfo info:new android.media.MediaCodecList(android.media.MediaCodecList.REGULAR_CODECS).getCodecInfos()){
                if(info.isEncoder())continue;
                for(String type:info.getSupportedTypes())if("video/avc".equalsIgnoreCase(type)){
                    text.append(info.getName());
                    if(Build.VERSION.SDK_INT>=29)text.append(info.isHardwareAccelerated()?" (Hardware)":" (keine Hardwarebeschleunigung gemeldet)");
                    text.append('\n');
                }
            }
        }catch(Exception e){text.append("Nicht ermittelbar");}
        new AlertDialog.Builder(this).setTitle("Codec-Diagnose").setMessage(text.toString()).setPositiveButton("OK",null).show();
    }
    private void toggleTools(){boolean visible=tools.getVisibility()==View.VISIBLE;tools.setVisibility(visible?View.GONE:View.VISIBLE);if(visible)hideBars();else showBars();}
    private void openSettings(){
        startActivity(new android.content.Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,android.net.Uri.parse("package:"+getPackageName())));
    }
    private void scan(){
        if(checkSelfPermission(CAMERA)!=PackageManager.PERMISSION_GRANTED){
            requesting=true;requestPermissions(new String[]{CAMERA},11);return;
        }
        startActivityForResult(new android.content.Intent(this,ScanActivity.class),20);
    }
    private void offerPermissions(){
        if(permissionsOffered)return;
        permissionsOffered=true;
        java.util.ArrayList<String> missing=new java.util.ArrayList<>();
        if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(NEARBY)!=PackageManager.PERMISSION_GRANTED)missing.add(NEARBY);
        if(Build.VERSION.SDK_INT>=37&&checkSelfPermission(LAN)!=PackageManager.PERMISSION_GRANTED)missing.add(LAN);
        if(missing.isEmpty())return;
        dialogOpen=true;
        new AlertDialog.Builder(this).setTitle("Lokales Netzwerk")
          .setMessage("Bitte erlaube Geräte in der Nähe bzw. den Zugriff auf das lokale Netzwerk, damit Live-Ausschnitt deinen PC erreichen kann.")
          .setPositiveButton("Zulassen",(d,w)->{dialogOpen=false;requesting=true;requestPermissions(missing.toArray(new String[0]),10);})
          .setNegativeButton("Später",(d,w)->{dialogOpen=false;startIfReady();})
          .setOnCancelListener(d->{dialogOpen=false;startIfReady();}).show();
    }
    @Override protected void onActivityResult(int request,int result,android.content.Intent data){
        super.onActivityResult(request,result,data);
        if(request==20&&result==RESULT_OK&&data!=null){
            try{Pairing p=new Pairing(data.getStringExtra("pairing"));stopStream();pairing=p;image.resetZoom();prefs.edit().putString("pairing",p.value).apply();startIfReady();}
            catch(Exception e){status.setText("Ungültiger Kopplungslink");}
        }
    }
    private void hideBars(){
        if(Build.VERSION.SDK_INT>=30){WindowInsetsController c=getWindow().getInsetsController();if(c!=null){c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);c.hide(WindowInsets.Type.systemBars());}}
        else getWindow().getDecorView().setSystemUiVisibility(5894);
    }
    private void showBars(){
        if(Build.VERSION.SDK_INT>=30){WindowInsetsController c=getWindow().getInsetsController();if(c!=null)c.show(WindowInsets.Type.systemBars());}
        else getWindow().getDecorView().setSystemUiVisibility(0);
    }
    private void prompt(){
        if(dialogOpen)return;
        dialogOpen=true;stopStream();
        EditText field=new EditText(this);field.setSingleLine(false);
        field.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI);
        field.setHint("https://192.168…:8765/…/#sha256=…");
        if(pairing!=null)field.setText(pairing.value);
        AlertDialog d=new AlertDialog.Builder(this).setTitle("PC koppeln")
            .setMessage("Den vollständigen HTTPS-Kopplungslink mit Fingerabdruck direkt vom eigenen PC übernehmen. Keine Links aus fremden Quellen verwenden.")
            .setView(field).setPositiveButton("Verbinden",null).setNegativeButton("Abbrechen",null).create();
        d.setOnDismissListener(a->{dialogOpen=false;startIfReady();});
        d.setOnShowListener(a->d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            try{Pairing p=new Pairing(field.getText().toString());prefs.edit().putString("pairing",p.value).apply();pairing=p;d.dismiss();}
            catch(Exception e){field.setError("Ungültiger HTTPS-Kopplungslink mit SHA-256-Fingerabdruck");}
        }));
        d.show();
    }
    @Override protected void onResume(){super.onResume();foreground=true;ui.removeCallbacks(watchdog);ui.post(watchdog);offerPermissions();startIfReady();}
    @Override protected void onPause(){foreground=false;ui.removeCallbacks(watchdog);stopStream();super.onPause();}
    @Override protected void onDestroy(){stopStream();worker.shutdownNow();decoder.shutdownNow();super.onDestroy();}
    private void startIfReady(){
        if(!foreground||dialogOpen||requesting||pairing==null||streaming)return;
        
        startStream();
    }
    @Override public void onRequestPermissionsResult(int r,String[] p,int[] g){
        super.onRequestPermissionsResult(r,p,g);
        if(r==10){requesting=false;startIfReady();}
        if(r==11){requesting=false;if(g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED)scan();else Toast.makeText(this,"Kamera nicht erlaubt. Kopplungslink manuell eingeben.",Toast.LENGTH_LONG).show();}
    }
    private void stopStream(){
        generation++;streaming=false;
        java.net.Socket socket=activeSocket;
        if(socket!=null)try{socket.close();}catch(java.io.IOException ignored){}
        synchronized(this){pendingJpeg=null;if(pendingFrame!=null){pendingFrame.recycle();pendingFrame=null;}}
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if(image!=null)image.setFrame(null);
        if(status!=null)status.setVisibility(View.VISIBLE);
    }
    private void startStream(){
        streaming=true;int id=++generation;Pairing p=pairing;
        lastFrame=SystemClock.elapsedRealtime();status.setText("Warte auf den PC …");
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        worker.submit(()->creditLoop(id,p));
    }
    private void creditLoop(int id,Pairing p){
        while(id==generation && !Thread.currentThread().isInterrupted()){
            javax.net.ssl.SSLSocket socket=null;
            try{
                socket=(javax.net.ssl.SSLSocket)p.tls.getSocketFactory().createSocket();
                activeSocket=socket;
                if(id!=generation)return;
                socket.setTcpNoDelay(true);socket.setReceiveBufferSize(65536);socket.setSoTimeout(2500);
                socket.connect(new java.net.InetSocketAddress(p.streamV2.getHost(),p.streamV2.getPort()),2500);
                javax.net.ssl.SSLParameters params=socket.getSSLParameters();
                params.setEndpointIdentificationAlgorithm("HTTPS");socket.setSSLParameters(params);
                socket.startHandshake();
                java.io.DataOutputStream out=new java.io.DataOutputStream(socket.getOutputStream());
                java.io.DataInputStream in=new java.io.DataInputStream(new java.io.BufferedInputStream(socket.getInputStream(),65536));
                String request="GET "+p.streamV2.getPath()+" HTTP/1.1\r\nHost: "+p.streamV2.getHost()+":"+p.streamV2.getPort()+"\r\nConnection: close\r\n\r\n";
                out.write(request.getBytes(java.nio.charset.StandardCharsets.US_ASCII));out.flush();
                int code=FrameProtocol.readResponse(in);
                if(code==404||code==501){socket.close();activeSocket=null;loop(id,p);return;}
                if(code!=200)throw new java.io.IOException("PC antwortet: HTTP "+code);
                while(id==generation){
                    FrameProtocol.Frame frame=FrameProtocol.readFrame(in);
                    if(id!=generation)return;
                    // Receipt acknowledgment before decoding: only newest JPEG is retained.
                    out.writeInt(frame.sequence);out.flush();
                    queueJpeg(id,frame.jpeg);
                }
            }catch(javax.net.ssl.SSLHandshakeException|javax.net.ssl.SSLPeerUnverifiedException e){
                ui.post(()->{if(id==generation){stopStream();status.setText("TLS-Prüfung fehlgeschlagen. Bitte neu koppeln.");status.setVisibility(View.VISIBLE);tools.setVisibility(View.VISIBLE);showBars();}});return;
            }catch(Exception e){
                ui.post(()->{if(id==generation){image.setFrame(null);status.setText("Verbindung unterbrochen – erneuter Versuch");status.setVisibility(View.VISIBLE);}});
            }finally{
                if(socket!=null)try{socket.close();}catch(java.io.IOException ignored){}
                if(activeSocket==socket)activeSocket=null;
            }
            if(id!=generation)return;
            try{Thread.sleep(500);}catch(InterruptedException e){Thread.currentThread().interrupt();return;}
        }
    }
    private synchronized void queueJpeg(int id,byte[] jpeg){
        if(id!=generation||decoder.isShutdown())return;
        pendingJpeg=jpeg;jpegGeneration=id;
        if(decoding)return;
        decoding=true;
        decoder.submit(this::decodeLatest);
    }
    private void decodeLatest(){
        while(!Thread.currentThread().isInterrupted()){
            byte[] data;int id;
            synchronized(this){
                data=pendingJpeg;id=jpegGeneration;pendingJpeg=null;
                if(data==null){decoding=false;return;}
            }
            if(id!=generation)continue;
            try{
                BitmapFactory.Options opts=new BitmapFactory.Options();opts.inJustDecodeBounds=true;
                BitmapFactory.decodeByteArray(data,0,data.length,opts);
                if(opts.outWidth<1||opts.outHeight<1||(long)opts.outWidth*opts.outHeight>33554432L)continue;
                opts.inJustDecodeBounds=false;
                Bitmap frame=BitmapFactory.decodeByteArray(data,0,data.length,opts);
                if(frame!=null)publishLatest(id,frame);
            }catch(RuntimeException ignored){}
        }
        synchronized(this){decoding=false;pendingJpeg=null;}
    }
    private void loop(int id,Pairing p){
        while(id==generation && !Thread.currentThread().isInterrupted()){
            HttpsURLConnection c=null;
            try{
                java.net.URL url=new java.net.URL(p.frame.toString().replaceFirst("/frame$", "/stream"));
                c=(HttpsURLConnection)url.openConnection(Proxy.NO_PROXY);
                c.setSSLSocketFactory(p.tls.getSocketFactory());
                c.setInstanceFollowRedirects(false);c.setConnectTimeout(2500);c.setReadTimeout(2500);c.setUseCaches(false);
                int code=c.getResponseCode();
                if(code==404 || code==501){c.disconnect();legacyLoop(id,p);return;}
                if(code!=200 || !"application/x-live-frames".equals(c.getContentType()))throw new java.io.IOException("Streaming nicht verfügbar");
                try(java.io.DataInputStream in=new java.io.DataInputStream(new java.io.BufferedInputStream(c.getInputStream(),65536))){
                    while(id==generation){
                        in.readInt();in.readInt();int length=in.readInt();
                        if(length<1 || length>33554432)throw new java.io.IOException("Bildgrenze");
                        byte[] data=new byte[length];in.readFully(data);
                        BitmapFactory.Options opts=new BitmapFactory.Options();opts.inJustDecodeBounds=true;
                        BitmapFactory.decodeByteArray(data,0,length,opts);
                        if(opts.outWidth<1 || opts.outHeight<1 || (long)opts.outWidth*opts.outHeight>33554432L)throw new java.io.IOException("Bildgröße");
                        opts.inJustDecodeBounds=false;
                        Bitmap frame=BitmapFactory.decodeByteArray(data,0,length,opts);
                        if(frame==null)continue;
                        publishLatest(id,frame);
                    }
                }
            }catch(SSLException e){
                ui.post(()->{if(id==generation){stopStream();status.setText("TLS-Prüfung fehlgeschlagen. Bitte neu koppeln.");status.setVisibility(View.VISIBLE);tools.setVisibility(View.VISIBLE);showBars();}});return;
            }catch(Exception e){
                ui.post(()->{if(id==generation){image.setFrame(null);status.setText("Verbindung unterbrochen – erneuter Versuch");status.setVisibility(View.VISIBLE);}});
                try{Thread.sleep(500);}catch(InterruptedException x){Thread.currentThread().interrupt();return;}
            }finally{if(c!=null)c.disconnect();}
        }
    }
    private Bitmap pendingFrame;
    private int pendingGeneration;
    private boolean renderPosted;
    private synchronized void publishLatest(int id,Bitmap frame){
        if(id!=generation){frame.recycle();return;}
        if(pendingFrame!=null)pendingFrame.recycle();
        pendingFrame=frame;pendingGeneration=id;
        if(renderPosted)return;
        renderPosted=true;
        ui.post(()->{
            Bitmap next;int gen;
            synchronized(MainActivity.this){next=pendingFrame;gen=pendingGeneration;pendingFrame=null;renderPosted=false;}
            if(next==null)return;
            if(gen!=generation){next.recycle();return;}
            image.setFrame(next);lastFrame=SystemClock.elapsedRealtime();status.setVisibility(View.GONE);
        });
    }
    private void legacyLoop(int id,Pairing p){
        while(id==generation && !Thread.currentThread().isInterrupted()){
            long start=SystemClock.elapsedRealtime();
            HttpsURLConnection c=null;Bitmap bitmap=null;String message=null;boolean fatal=false;int fps=10;
            try{
                c=(HttpsURLConnection)p.frame.openConnection(Proxy.NO_PROXY);
                c.setSSLSocketFactory(p.tls.getSocketFactory()); // retain standard hostname verification
                c.setInstanceFollowRedirects(false);c.setConnectTimeout(2500);c.setReadTimeout(2500);c.setUseCaches(false);
                int code=c.getResponseCode();
                try{fps=Math.max(5,Math.min(20,Integer.parseInt(c.getHeaderField("X-Frame-Rate"))));}catch(Exception ignored){}
                if(code==404){fatal=true;throw new IllegalStateException("Zugang ungültig");}
                if(code!=200)throw new IllegalStateException("PC antwortet: HTTP "+code);
                if(!"image/jpeg".equalsIgnoreCase(c.getContentType()))throw new IllegalStateException("Unerwartetes Bildformat");
                byte[] data;
                try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
                    byte[] chunk=new byte[16384];int n;while((n=in.read(chunk))!=-1){if(id!=generation||out.size()+n>33554432||SystemClock.elapsedRealtime()-start>5000)throw new IllegalStateException("Bildgrenze");out.write(chunk,0,n);}data=out.toByteArray();
                }
                BitmapFactory.Options options=new BitmapFactory.Options();options.inJustDecodeBounds=true;BitmapFactory.decodeByteArray(data,0,data.length,options);
                if(options.outWidth<1||options.outHeight<1||(long)options.outWidth*options.outHeight>33554432L)throw new IllegalStateException("Ungültige Bildgröße");
                options.inJustDecodeBounds=false;
                options.inSampleSize=1;
                bitmap=BitmapFactory.decodeByteArray(data,0,data.length,options);
                if(bitmap==null)throw new IllegalStateException("Bildfehler");
            }catch(SSLException e){fatal=true;message="TLS-Prüfung fehlgeschlagen. Prüfe den PC und kopple bewusst neu.";}
            catch(Exception e){message=fatal?"Zugang ungültig. Bitte neu koppeln.":e instanceof java.net.SocketTimeoutException?"Zeitüberschreitung – PC und WLAN prüfen":e instanceof java.net.ConnectException?"PC nicht erreichbar – Übertragung prüfen":e instanceof SecurityException?"Netzwerkzugriff nicht erlaubt – App-Berechtigungen prüfen":e instanceof IllegalStateException?e.getMessage():"Keine Verbindung ("+e.getClass().getSimpleName()+") – erneuter Versuch";}
            finally{if(c!=null)c.disconnect();}
            final Bitmap frame=bitmap;final String msg=message;final boolean halt=fatal;
            java.util.concurrent.CountDownLatch shown=new java.util.concurrent.CountDownLatch(1);
            ui.post(()->{try{
                if(id!=generation){if(frame!=null)frame.recycle();return;}
                if(frame!=null){image.setFrame(frame);lastFrame=SystemClock.elapsedRealtime();status.setVisibility(View.GONE);}
                else{image.setFrame(null);status.setText(msg);status.setVisibility(View.VISIBLE);}
                if(halt){stopStream();status.setText(msg);tools.setVisibility(View.VISIBLE);showBars();}
            }finally{shown.countDown();}});
            try{shown.await();if(halt)break;Thread.sleep(msg==null?Math.max(1,1000/fps-(SystemClock.elapsedRealtime()-start)):1200);}
            catch(InterruptedException e){Thread.currentThread().interrupt();break;}
        }
    }
}

