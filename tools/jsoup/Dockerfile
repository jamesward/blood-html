FROM eclipse-temurin:21-jdk
WORKDIR /app
ADD https://repo1.maven.org/maven2/org/jsoup/jsoup/1.24.1/jsoup-1.24.1.jar jsoup.jar
COPY Main.java Main.java
COPY corpus corpus
ENTRYPOINT ["java", "-cp", "jsoup.jar", "Main.java", "corpus"]
