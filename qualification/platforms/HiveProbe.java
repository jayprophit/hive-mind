import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import org.json.JSONObject;

// Run in Android's ART runtime. Only talk to the host through adb reverse.
public final class HiveProbe {
    static JSONObject read(String route) throws Exception {
        try (Socket socket = new Socket()) {
            socket.connect(new InetSocketAddress("127.0.0.1", 18787), 15000);
            socket.setSoTimeout(15000);
            String request = "GET /api/" + route + " HTTP/1.0\r\nHost: localhost\r\nConnection: close\r\n\r\n";
            socket.getOutputStream().write(request.getBytes(StandardCharsets.US_ASCII));
            InputStream input = socket.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = input.read(buf)) != -1) {
                if (out.size() + n > 1048576) throw new Exception("Response too large");
                out.write(buf, 0, n);
            }
            String response = out.toString("UTF-8");
            int split = response.indexOf("\r\n\r\n");
            if (split < 0 || !response.startsWith("HTTP/1.") || !response.startsWith(" 200 ", 8))
                throw new Exception("Bad HTTP response for " + route);
            return new JSONObject(response.substring(split + 4));
        }
    }

    public static void main(String[] args) throws Exception {
        JSONObject health = read("health");
        if (!"hive-mind".equals(health.getString("service")) || !"ok".equals(health.getString("status")))
            throw new Exception("Bad health response");
        if (read("research").getJSONArray("proposals").length() < 1)
            throw new Exception("No proposals");
        System.out.println("HIVE_ANDROID_PASS health and research via ART");
    }
}
