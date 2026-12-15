package de.liveausschnitt.secure;

import java.io.*;
import java.nio.charset.StandardCharsets;

public final class ProtocolTest {
    static void check(boolean yes){if(!yes)throw new AssertionError();}
    static byte[] header(int length)throws IOException{
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        DataOutputStream out=new DataOutputStream(bytes);out.writeInt(-1);out.writeInt(1000);out.writeInt(length);return bytes.toByteArray();
    }
    static void reject(byte[] data)throws Exception{
        try{FrameProtocol.readFrame(new DataInputStream(new ByteArrayInputStream(data)));throw new AssertionError("Malformed accepted");}catch(IOException expected){}
    }
    public static void main(String[] args)throws Exception{
        byte[] raw=header(3);ByteArrayOutputStream bytes=new ByteArrayOutputStream();bytes.write(raw);bytes.write(new byte[]{1,2,3});
        FrameProtocol.Frame f=FrameProtocol.readFrame(new DataInputStream(new ByteArrayInputStream(bytes.toByteArray())));
        check(f.sequence==-1&&f.jpeg.length==3&&f.jpeg[2]==3);
        reject(header(-1));reject(header(0));reject(header(FrameProtocol.MAX_BYTES+1));reject(header(3));reject(new byte[4]);
        String response="HTTP/1.0 200 OK\r\nContent-Type: application/x-live-frames-v2\r\n\r\n";
        ByteArrayInputStream stream=new ByteArrayInputStream((response+"A").getBytes(StandardCharsets.US_ASCII));
        check(FrameProtocol.readResponse(stream)==200&&stream.read()==65);
        check(FrameProtocol.readResponse(new ByteArrayInputStream("HTTP/1.0 404 Not Found\r\n\r\n".getBytes(StandardCharsets.US_ASCII)))==404);
        try{FrameProtocol.readResponse(new ByteArrayInputStream("HTTP/1.0 200 OK\r\n\r\n".getBytes(StandardCharsets.US_ASCII)));throw new AssertionError();}catch(IOException expected){}
        String hash=String.join("",java.util.Collections.nCopies(64,"a"));
        Pairing p=new Pairing("https://192.168.42.101:8765/local_test_token_1234/#sha256="+hash);
        check(p.streamV2.getPath().endsWith("/stream-v2")&&p.frame.getPath().endsWith("/frame"));
        for(String bad:new String[]{"http://192.168.1.5:8765/local_test_token_1234/#sha256="+hash,
                 "https://8.8.8.8:8765/local_test_token_1234/#sha256="+hash,
                 "https://192.168.1.5:8765/local_test_token_1234/"}){
            try{new Pairing(bad);throw new AssertionError("Invalid pairing accepted");}catch(IllegalArgumentException expected){}
        }
        System.out.println("Protocol framing, bounds, response parsing, pairing checks passed.");
    }
}
