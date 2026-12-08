
package org.fog.test.perfeval;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.LinkedList;
import java.util.List;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;

import org.cloudbus.cloudsim.Host;
import org.cloudbus.cloudsim.Log;
import org.cloudbus.cloudsim.Pe;
import org.cloudbus.cloudsim.Storage;
import org.cloudbus.cloudsim.core.CloudSim;
import org.cloudbus.cloudsim.power.PowerHost;
import org.cloudbus.cloudsim.provisioners.RamProvisionerSimple;
import org.cloudbus.cloudsim.sdn.overbooking.BwProvisionerOverbooking;
import org.cloudbus.cloudsim.sdn.overbooking.PeProvisionerOverbooking;

import org.fog.application.Application;
import org.fog.application.AppEdge;
import org.fog.application.AppLoop;
import org.fog.application.selectivity.FractionalSelectivity;

import org.fog.entities.Actuator;
import org.fog.entities.FogBroker;
import org.fog.entities.FogDevice;
import org.fog.entities.FogDeviceCharacteristics;
import org.fog.entities.Sensor;
import org.fog.entities.Tuple;

import org.fog.placement.Controller;
import org.fog.placement.ModuleMapping;
import org.fog.placement.ModulePlacementEdgewards;

import org.fog.policy.AppModuleAllocationPolicy;
import org.fog.scheduler.StreamOperatorScheduler;

import org.fog.utils.Config;
import org.fog.utils.FogLinearPowerModel;
import org.fog.utils.FogUtils;
import org.fog.utils.NetworkUsageMonitor;
import org.fog.utils.TimeKeeper;
import org.fog.utils.distribution.DeterministicDistribution;

import java.nio.file.Path;
import java.nio.file.Paths;

public class RailSenseML {

    static List<FogDevice> devices = new ArrayList<>();
    static List<Sensor> sensors = new ArrayList<>();
    static List<Actuator> actuators = new ArrayList<>();

    static final int SECTIONS = 3;
    static final double SENSOR_INTERVAL = 100.0;

    public static void main(String[] args) {
        try {
            if (args.length == 2 && "--single".equals(args[0])) {
                runSingle("EDGE".equalsIgnoreCase(args[1]));
                return;
            }

            // Run each configuration in a separate JVM so CloudSim/iFogSim
            // static state is fully reset between experiments.
            double[] edge = runIsolatedExperiment("EDGE");
            double[] cloud = runIsolatedExperiment("CLOUD");

            System.out.println("========================================");
            System.out.println("       RAILSENSE EDGE vs CLOUD");
            System.out.println("========================================");
            System.out.printf("%-25s %10s %10s%n", "Parameter", "EDGE", "CLOUD");
            System.out.println();
            System.out.printf("%-25s %10.2f %10.2f%n", "Sensor-to-alert (ms)", edge[0] * 1000.0, cloud[0] * 1000.0);
            System.out.printf("%-25s %10.2f %10.2f%n", "Network usage", edge[1], cloud[1]);
            System.out.println("========================================");

            saveComparisonCsv(edge, cloud);
            launchDashboard();

        } catch (Exception e) {
            System.err.println("RailSense comparison failed: " + e.getMessage());
            e.printStackTrace();
        }
    }



private static void saveComparisonCsv(double[] edge, double[] cloud) throws Exception {
    Path output = Path.of(System.getProperty("user.dir"), "railsense_edge_cloud_comparison.csv");
    String timestamp = LocalDateTime.now().toString();

    String csv = "run_timestamp,architecture,latency_seconds,latency_ms,network_usage,edge_mips_per_device,cloud_mips\n"
            + timestamp + ",EDGE," + edge[0] + "," + (edge[0] * 1000.0) + "," + edge[1] + ",15000,44800\n"
            + timestamp + ",CLOUD," + cloud[0] + "," + (cloud[0] * 1000.0) + "," + cloud[1] + ",15000,44800\n";

    Files.writeString(output, csv);
    System.out.println("Comparison results saved to: " + output.toAbsolutePath());
}

private static void launchDashboard() {
    try {
    	Path appPath = Path.of(
    		    System.getProperty("user.dir"),
    		    "Python",
    		    "app.py"
    		).toAbsolutePath();

        if (!Files.exists(appPath)) {
            System.out.println("Dashboard app.py not found at: " + appPath);
            System.out.println("Place app.py in the Java working directory to launch it automatically.");
            return;
        }

        // Start Streamlit after both simulations finish. Streamlit opens the dashboard
        // in the default browser. Keep the dashboard process independent of this JVM.
        ProcessBuilder builder = new ProcessBuilder(
                "python", "-m", "streamlit", "run", appPath.toString()
        );
        builder.directory(appPath.getParent().toFile());
        builder.redirectOutput(ProcessBuilder.Redirect.DISCARD);
        builder.redirectError(ProcessBuilder.Redirect.DISCARD);
        builder.start();

        System.out.println("Launching RailSense dashboard in your browser...");
    } catch (Exception e) {
        System.err.println("Could not launch Streamlit automatically: " + e.getMessage());
        System.err.println("You can start it manually with: python -m streamlit run app.py");
    }
}

private static double[] runIsolatedExperiment(String mode) throws Exception {

    String javaExecutable = System.getProperty("java.home")
            + java.io.File.separator + "bin"
            + java.io.File.separator + "java";

    String classPath = System.getProperty("java.class.path");

    Process process = new ProcessBuilder(
            javaExecutable,
            "-cp",
            classPath,
            RailSenseML.class.getName(),
            "--single",
            mode
    ).redirectErrorStream(true).start();

    String output = new String(
            process.getInputStream().readAllBytes(),
            java.nio.charset.StandardCharsets.UTF_8
    );

    int exitCode = process.waitFor();

    if (exitCode != 0) {
        throw new IllegalStateException(
                mode + " simulation failed:\n" + output
        );
    }

    Double latency = null;
    Double network = null;

    for (String line : output.split("\\R")) {

        // Prefer the explicit result emitted by the child simulation.
        if (line.startsWith("RESULT_SENSOR_TO_ALERT_SECONDS=")) {
            String value = line.substring(
                    "RESULT_SENSOR_TO_ALERT_SECONDS=".length()
            ).trim();
            latency = Double.parseDouble(value);
        }

        // Fallback: parse the actuator-inclusive AppLoop line printed by iFogSim.
        // Example: [sensor_processor, random_forest_detector, MAINTENANCE_ALERT] ---> 42.03
        if (line.contains("[sensor_processor, random_forest_detector, MAINTENANCE_ALERT]")
                && line.contains("--->")) {
            String value = line.substring(line.lastIndexOf("--->") + 4).trim();
            latency = Double.parseDouble(value);
        }

        if (line.contains("Total network usage")) {
            String value = line.substring(line.lastIndexOf("=") + 1).trim();
            network = Double.parseDouble(value);
        }
    }

    if (latency == null || network == null) {
        throw new IllegalStateException(
                "Could not extract metrics for " + mode
                        + ". Expected actuator-inclusive AppLoop and network usage. Child output:\n" + output
        );
    }

    return new double[] { latency, network };
}


    private static double getAverageLoopLatencySeconds() {
        for (Double value : TimeKeeper.getInstance().getLoopIdToCurrentAverage().values()) {
            if (value != null && value > 0) return value;
        }
        return 0.0;
    }

    private static void runSingle(boolean EDGE_ML) {


        try {
            Log.disable();

            CloudSim.init(1, Calendar.getInstance(), false);
            Config.MAX_SIMULATION_TIME = 5000;

            String appId = "railsense_ml";
            FogBroker broker = new FogBroker("railsense-broker");

            createDevices(broker.getId(), appId);

            Application app = createApplication(appId, broker.getId());
            app.setUserId(broker.getId());


            ModuleMapping mapping = ModuleMapping.createModuleMapping();
// Sensor preprocessing stays at Edge
            for (int i = 1; i <= SECTIONS; i++) {
            	String edgeName = "edge-section-" + i;

            	mapping.addModuleToDevice(
            			"sensor_processor",
            			edgeName
            			);
            }

            // Change ML inference placement
            if (EDGE_ML) {

            	for (int i = 1; i <= SECTIONS; i++) {
            		mapping.addModuleToDevice(
            				"random_forest_detector",
            				"edge-section-" + i
            				);
            	}

            	System.out.println("Experiment: EDGE ML");

            } else {

            	mapping.addModuleToDevice(
            			"random_forest_detector",
            			"cloud"
            			);

            	System.out.println("Experiment: CLOUD ML");
            }

            // Cloud analytics
            mapping.addModuleToDevice(
            		"cloud_analytics",
            		"cloud"
            		);


            Controller controller = new Controller(
                    "railsense-controller",
                    devices,
                    sensors,
                    actuators
            );

            controller.submitApplication(
                    app,
                    new ModulePlacementEdgewards(
                            devices,
                            sensors,
                            actuators,
                            app,
                            mapping
                    )
            );

            TimeKeeper.getInstance().setSimulationStartTime(
                    Calendar.getInstance().getTimeInMillis()
            );
CloudSim.startSimulation();
            CloudSim.stopSimulation();

            // This AppLoop ends at the maintenance actuator. TimeKeeper reports
            // the simulated elapsed time for the complete configured loop.
            double sensorToAlertSeconds = getAverageLoopLatencySeconds();

            if (sensorToAlertSeconds <= 0.0) {
                throw new IllegalStateException(
                        "No completed sensor-to-alert AppLoop was recorded. "
                        + "Check the AppLoop path and actuator tuple mapping."
                );
            }

            double networkUsage = NetworkUsageMonitor.getNetworkUsage();
            System.out.println("RESULT_SENSOR_TO_ALERT_SECONDS=" + sensorToAlertSeconds);
            System.out.println("RESULT_NETWORK_USAGE=" + networkUsage);

        } catch (Exception e) {
            System.err.println("RailSense simulation failed:");
            e.printStackTrace();
            throw new RuntimeException(e);
        }
    }


    private static void createDevices(int userId, String appId) {

        FogDevice cloud = createFogDevice(
                "cloud", 44800, 40000, 10000, 10000,
                0, 0.01, 300.0, 180.0
        );
        cloud.setParentId(-1);
        devices.add(cloud);

        // 15,000 MIPS per Edge device gives 45,000 total MIPS across 3 sections,
        // approximately matching the Cloud device's 44,800 MIPS for a fairer comparison.
        for (int i = 1; i <= SECTIONS; i++) {

            FogDevice edge = createFogDevice(
                    "edge-section-" + i,
                    15000, 4000, 10000, 10000,
                    1, 0.0, 107.339, 83.4333
            );

            edge.setParentId(cloud.getId());
            // iFogSim latency is in seconds: 0.020 seconds = 20 ms.
            edge.setUplinkLatency(0.030);
            devices.add(edge);

            createSectionSensors(i, edge, userId, appId);
        }
    }

    private static void createSectionSensors(
            int section, FogDevice edge, int userId, String appId) {

        String id = String.valueOf(section);

        addSensor("train-" + id + "-accelerometer",
                "VIBRATION", edge, userId, appId);

        addSensor("train-" + id + "-temperature",
                "TEMPERATURE", edge, userId, appId);

        addSensor("train-" + id + "-gps",
                "GPS", edge, userId, appId);

        addSensor("track-" + id + "-vibration",
                "TRACK_VIBRATION", edge, userId, appId);

        addSensor("track-" + id + "-strain",
                "STRAIN", edge, userId, appId);

        Actuator maintenance = new Actuator(
                "maintenance-team-" + id,
                userId,
                appId,
                "MAINTENANCE_ALERT"
        );

        maintenance.setGatewayDeviceId(edge.getId());
        maintenance.setLatency(1.0);
        actuators.add(maintenance);
    }

    private static void addSensor(
            String name, String type, FogDevice edge,
            int userId, String appId) {

        Sensor sensor = new Sensor(
                name,
                type,
                userId,
                appId,
                new DeterministicDistribution(SENSOR_INTERVAL)
        );

        sensor.setGatewayDeviceId(edge.getId());
        sensor.setLatency(2.0);
        sensors.add(sensor);
    }

    private static Application createApplication(
            String appId, int userId) {

        Application app = Application.createApplication(appId, userId);

        app.addAppModule("sensor_processor", 10);
        app.addAppModule("random_forest_detector", 10);
        app.addAppModule("cloud_analytics", 10);

        addSensorEdge(app, "VIBRATION", 1000, 500);
        addSensorEdge(app, "TEMPERATURE", 500, 300);
        addSensorEdge(app, "GPS", 300, 200);
        addSensorEdge(app, "TRACK_VIBRATION", 1000, 500);
        addSensorEdge(app, "STRAIN", 700, 400);

        app.addAppEdge(
                "sensor_processor",
                "random_forest_detector",
                1500, 1000,
                "PROCESSED_SENSOR_DATA",
                Tuple.UP,
                AppEdge.MODULE
        );

        app.addAppEdge(
                "random_forest_detector",
                "cloud_analytics",
                1000, 1000,
                "PREDICTION_REPORT",
                Tuple.UP,
                AppEdge.MODULE
        );

        app.addAppEdge(
                "random_forest_detector",
                "MAINTENANCE_ALERT",
                500, 500, 500,
                "MAINTENANCE_ALERT",
                Tuple.DOWN,
                AppEdge.ACTUATOR
        );

        String[] sensorTypes = {
                "VIBRATION", "TEMPERATURE", "GPS",
                "TRACK_VIBRATION", "STRAIN"
        };

        for (String type : sensorTypes) {
            app.addTupleMapping(
                    "sensor_processor",
                    type,
                    "PROCESSED_SENSOR_DATA",
                    new FractionalSelectivity(1.0)
            );
        }

        app.addTupleMapping(
                "random_forest_detector",
                "PROCESSED_SENSOR_DATA",
                "PREDICTION_REPORT",
                new FractionalSelectivity(1.0)
        );

        app.addTupleMapping(
                "random_forest_detector",
                "PROCESSED_SENSOR_DATA",
                "MAINTENANCE_ALERT",
                new FractionalSelectivity(0.2)
        );

        // Measure the simulated loop through delivery of the maintenance alert.
        // The final path element is the actuator type used by the MAINTENANCE_ALERT
        // AppEdge and by the Actuator instances created for each section.
        List<String> loopPath = new ArrayList<>();
        loopPath.add("sensor_processor");
        loopPath.add("random_forest_detector");
        loopPath.add("MAINTENANCE_ALERT");

        List<AppLoop> loops = new ArrayList<>();
        loops.add(new AppLoop(loopPath));
        app.setLoops(loops);

        return app;
    }

    private static void addSensorEdge(
            Application app, String type, int tupleSize, int cpuLength) {

        app.addAppEdge(
                type,
                "sensor_processor",
                tupleSize,
                cpuLength,
                type,
                Tuple.UP,
                AppEdge.SENSOR
        );
    }

    private static FogDevice createFogDevice(
            String name, long mips, int ram,
            long upBw, long downBw, int level,
            double ratePerMips, double busyPower, double idlePower) {

        List<Pe> peList = new ArrayList<>();

        peList.add(new Pe(
                0,
                new PeProvisionerOverbooking(mips)
        ));

        int hostId = FogUtils.generateEntityId();

        PowerHost host = new PowerHost(
                hostId,
                new RamProvisionerSimple(ram),
                new BwProvisionerOverbooking(10000),
                1000000,
                peList,
                new StreamOperatorScheduler(peList),
                new FogLinearPowerModel(busyPower, idlePower)
        );

        List<Host> hostList = new ArrayList<>();
        hostList.add(host);

        FogDeviceCharacteristics characteristics =
                new FogDeviceCharacteristics(
                        "x86", "Linux", "Xen",
                        host, 10.0, 3.0,
                        0.05, 0.001, 0.0
                );

        FogDevice device = null;

        try {
            device = new FogDevice(
                    name,
                    characteristics,
                    new AppModuleAllocationPolicy(hostList),
                    new LinkedList<Storage>(),
                    10,
                    upBw,
                    downBw,
                    0,
                    ratePerMips
            );
        } catch (Exception e) {
            throw new RuntimeException("Could not create device: " + name, e);
        }

        device.setLevel(level);
        return device;
    }


}
