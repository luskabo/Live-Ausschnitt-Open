package de.liveausschnitt.secure;

import java.io.*;
import java.nio.charset.StandardCharsets;

/** Wire format shared with latest_stream.py. Exactly one frame in flight. */
final class FrameProtocol {
    static final int MAX_BYTES = 32 * 1024 * 1024;
    static final class Frame {
        final int sequence;
        final byte[] jpeg;
        Frame(int sequence, byte[] jpeg) { this.sequence=sequence; this.jpeg=jpeg; }
    }
    static Frame readFrame(DataInputStream in) throws IOException {
        int seq=in.readInt(); in.readInt(); int length=in.readInt();
        if(length<=0 || length>MAX_BYTES)throw new IOException("Ungültige Bildlänge");
        byte[] bytes=new byte[length]; in.readFully(bytes);
        return new Frame(seq,bytes);
    }
    static int readResponse(InputStream input) throws IOException {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        int tail=0;
        while(out.size()<8192){
            int b=input.read(); if(b<0)throw new EOFException("HTTP-Kopf unvollständig");
            out.write(b); tail=(tail<<8)|b;
            if(tail==0x0d0a0d0a){
                String[] lines=new String(out.toByteArray(),StandardCharsets.US_ASCII).split("\r\n");
                String[] status=lines[0].split(" ",3);
                if(status.length<2||!status[0].matches("HTTP/1\\.[01]")||!status[1].matches("[0-9]{3}"))throw new IOException("Ungültige HTTP-Antwort");
                int code=Integer.parseInt(status[1]);
                if(code==200){
                    boolean type=false;
                    for(String line:lines)if(line.equalsIgnoreCase("Content-Type: application/x-live-frames-v2"))type=true;
                    if(!type)throw new IOException("Unerwartetes Streamingformat");
                }
                return code;
            }
        }
        throw new IOException("HTTP-Kopf zu groß");
    }
}
