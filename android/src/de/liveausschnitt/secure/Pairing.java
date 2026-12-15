package de.liveausschnitt.secure;

import java.net.URI;
import java.net.URL;
import java.security.MessageDigest;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import javax.net.ssl.SSLContext;
import javax.net.ssl.X509TrustManager;

final class Pairing {
    final String value;
    final URL frame;
    final URL streamV2;
    final SSLContext tls;

    Pairing(String input) throws Exception {
        URI uri = new URI(input.trim());
        if (!"https".equals(uri.getScheme()) || uri.getRawUserInfo() != null
                || uri.getRawQuery() != null || uri.getPort() != 8765
                || !isPrivateIp(uri.getHost()) || uri.getRawPath() == null
                || !uri.getRawPath().matches("/[A-Za-z0-9_-]{16,128}/"))
            throw new IllegalArgumentException("Nur den HTTPS-Kopplungslink vom eigenen PC verwenden.");
        String fragment = uri.getRawFragment();
        if (fragment == null || !fragment.matches("sha256=[A-Fa-f0-9]{64}"))
            throw new IllegalArgumentException("Der SHA-256-Zertifikatfingerabdruck fehlt.");
        byte[] expected = new byte[32];
        for (int i=0;i<32;i++) expected[i]=(byte)Integer.parseInt(fragment.substring(7+2*i,9+2*i),16);
        value = input.trim();
        frame = new URI("https", null, uri.getHost(), uri.getPort(), uri.getPath()+"frame", null, null).toURL();
        streamV2 = new URI("https", null, uri.getHost(), uri.getPort(), uri.getPath()+"stream-v2", null, null).toURL();
        final String expectedHost=uri.getHost();
        tls = SSLContext.getInstance("TLS");
        tls.init(null, new javax.net.ssl.TrustManager[]{new X509TrustManager(){
            @Override public void checkClientTrusted(X509Certificate[] c,String a) throws CertificateException {
                throw new CertificateException("Client-Zertifikat nicht unterstützt");
            }
            @Override public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            @Override public void checkServerTrusted(X509Certificate[] chain,String auth) throws CertificateException {
                if (chain == null || chain.length == 0) throw new CertificateException("Zertifikat fehlt");
                chain[0].checkValidity();
                try {
                    byte[] actual=MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded());
                    if (!MessageDigest.isEqual(expected,actual)) throw new CertificateException("Zertifikat stimmt nicht überein");
                    // Explicit IP SAN validation for the raw SSLSocket as well as HTTPS fallback.
                    boolean sanMatch=false;
                    java.util.Collection<java.util.List<?>> sans=chain[0].getSubjectAlternativeNames();
                    if(sans!=null)for(java.util.List<?> san:sans){
                        if(san.size()>=2 && Integer.valueOf(7).equals(san.get(0)) && expectedHost.equals(san.get(1)))sanMatch=true;
                    }
                    if(!sanMatch)throw new CertificateException("Zertifikat gilt nicht für die PC-IP");
                    if (chain[0].getBasicConstraints() != -1) throw new CertificateException("Kein Serverzertifikat");
                    java.util.List<String> usage=chain[0].getExtendedKeyUsage();
                    if(usage==null || !usage.contains("1.3.6.1.5.5.7.3.1")) throw new CertificateException("Server-Authentifizierung fehlt");
                } catch (CertificateException e){throw e;} catch(Exception e){throw new CertificateException(e);}
            }
        }},null);
    }
    static boolean isPrivateIp(String host){
        if(host==null || !host.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}"))return false;
        String[] parts=host.split("\\.");
        int[] a=new int[4];
        for(int i=0;i<4;i++){a[i]=Integer.parseInt(parts[i]);if(a[i]>255 || !parts[i].equals(Integer.toString(a[i])))return false;}
        return a[0]==10 || (a[0]==172 && a[1]>=16 && a[1]<=31) || (a[0]==192 && a[1]==168);
    }
}

