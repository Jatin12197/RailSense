
package org.fog.test.perfeval;

import java.io.BufferedReader;
import java.io.FileReader;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class RailSenseMLClient {

    private static final String CSV_PATH =
            "Data/railsense_ml_dataset.csv";

    private static final String API_URL =
            "http://127.0.0.1:8000/predict";

    public static void main(String[] args) {

        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(10))
                .build();

        int total = 0;
        int normal = 0;
        int warning = 0;
        int anomaly = 0;
        int failed = 0;

        Pattern predictionPattern =
                Pattern.compile("\"prediction\"\\s*:\\s*\"([^\"]+)\"");

        System.out.println("\n========== RAILSENSE ML INTEGRATION ==========");
        System.out.println("Python Random Forest API connected");
        System.out.println("Reading railway dataset...\n");

        try (BufferedReader reader =
                new BufferedReader(new FileReader(CSV_PATH))) {

            reader.readLine(); // Skip CSV header

            String line;

            while ((line = reader.readLine()) != null) {

                if (line.trim().isEmpty()) {
                    continue;
                }

                String[] values = line.split(",");

                if (values.length != 8) {
                    failed++;
                    continue;
                }

                int section = Integer.parseInt(values[1].trim());
                double temperature = Double.parseDouble(values[2].trim());
                double vibration = Double.parseDouble(values[3].trim());
                double strain = Double.parseDouble(values[4].trim());

                String json = String.format(
                		java.util.Locale.US,
                        "{\"timestamp\":\"%s\"," +
                        "\"temperature_c\":%.2f," +
                        "\"vibration_rms_g\":%.3f," +
                        "\"strain_microstrain\":%.1f," +
                        "\"section_id\":%d}",
                        values[0].trim(),
                        temperature,
                        vibration,
                        strain,
                        section
                );

                HttpRequest request = HttpRequest.newBuilder()
                        .uri(URI.create(API_URL))
                        .header("Content-Type", "application/json")
                        .timeout(Duration.ofSeconds(20))
                        .POST(HttpRequest.BodyPublishers.ofString(json))
                        .build();

                try {
                    HttpResponse<String> response = client.send(
                            request,
                            HttpResponse.BodyHandlers.ofString()
                    );

                    if (response.statusCode() != 200) {
                        failed++;
                        continue;
                    }

                    Matcher matcher =
                            predictionPattern.matcher(response.body());

                    if (!matcher.find()) {
                        failed++;
                        continue;
                    }

                    String result = matcher.group(1);

                    if ("Normal".equals(result)) {
                        normal++;
                    } else if ("Warning".equals(result)) {
                        warning++;
                    } else if ("Anomaly".equals(result)) {
                        anomaly++;
                    }

                    total++;

                    if (total <= 5) {
                        System.out.println(
                                "Record " + total +
                                " | Section " + section +
                                " | Prediction: " + result
                        );
                    }

                } catch (Exception e) {
                    failed++;
                    System.err.println(
                            "API request failed: " + e.getMessage()
                    );
                }
            }

            System.out.println("\n========== PREDICTION SUMMARY ==========");
            System.out.println("Successfully processed: " + total);
            System.out.println("Normal predictions    : " + normal);
            System.out.println("Warning predictions   : " + warning);
            System.out.println("Anomaly predictions   : " + anomaly);
            System.out.println("Failed records        : " + failed);
            System.out.println("========================================");

        } catch (Exception e) {
            System.err.println("Dataset processing failed:");
            e.printStackTrace();
        }
    }
}
