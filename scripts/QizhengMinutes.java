import java.io.*;
import java.nio.charset.StandardCharsets;

/** Apply the pinned upstream command to each tab-delimited minute, with no network. */
public class QizhengMinutes {
    public static void main(String[] args) throws Exception {
        BufferedReader reader = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String line;
        while ((line = reader.readLine()) != null) {
            String[] row = line.split("\t", -1);
            if (row.length != 5) throw new IllegalArgumentException("Expected timestamp, longitude, latitude, offset and gender");
            QizhengCli.main(new String[]{args[0], row[0], row[1], row[2], row[3], row[4], "natal"});
        }
    }
}
