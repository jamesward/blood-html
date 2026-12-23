import java.nio.file.*;
import java.util.*;
import org.jsoup.Jsoup;

// Prints, for each file in the directory given, its name and jsoup's Document.text() as base64.
public class Main {
  public static void main(String[] args) throws Exception {
    List<Path> files = new ArrayList<>();
    try (var s = Files.list(Path.of(args[0]))) { s.sorted().forEach(files::add); }
    for (Path p : files) {
      String text = Jsoup.parse(Files.readString(p)).text();
      System.out.println(p.getFileName() + " " + Base64.getEncoder().encodeToString(text.getBytes("UTF-8")));
    }
  }
}
