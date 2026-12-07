package nz.webshop;

import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.PosixFilePermissions;
import java.time.Duration;
import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import org.springframework.test.context.DynamicPropertyRegistry;

/** Owns only a newly created temporary directory and its own mysqld child process. */
final class IsolatedMySql {
    private final Path directory;
    private final String password = UUID.randomUUID().toString().replace("-", "");
    private Process server;
    private int port;
    private boolean closed;

    private IsolatedMySql() throws IOException {
        directory = Files.createTempDirectory("webshop-mysql-", PosixFilePermissions.asFileAttribute(
                PosixFilePermissions.fromString("rwx------")));
    }

    /**
     * Points a Spring test at a fresh isolated MySQL (localIntegrationTest) or at the disposable
     * database given by WEBSHOP_TEST_DB_* (integrationTest). Never use the running shop database.
     */
    static void configure(DynamicPropertyRegistry registry) {
        if (Boolean.getBoolean("webshop.test.isolatedMysql")) {
            var mysql = start();
            registry.add("spring.datasource.url", mysql::url);
            registry.add("spring.datasource.username", () -> "webshop_test");
            registry.add("spring.datasource.password", mysql::password);
        } else {
            registry.add("spring.datasource.url", () -> System.getenv("WEBSHOP_TEST_DB_URL"));
            registry.add("spring.datasource.username", () -> System.getenv("WEBSHOP_TEST_DB_USERNAME"));
            registry.add("spring.datasource.password", () -> System.getenv("WEBSHOP_TEST_DB_PASSWORD"));
        }
        registry.add("spring.flyway.locations", () -> "classpath:db/migration,classpath:db/local");
    }

    static IsolatedMySql start() {
        IsolatedMySql instance = null;
        try {
            instance = new IsolatedMySql();
            instance.initialize();
            var owned = instance;
            Runtime.getRuntime().addShutdownHook(new Thread(owned::close, "webshop-test-mysql-cleanup"));
            return instance;
        } catch (Exception exception) {
            if (instance != null) instance.close();
            throw new IllegalStateException("Could not start isolated MySQL. Install MySQL 8 mysqld and mysql, or use integrationTest with an isolated database.", exception);
        }
    }

    private void initialize() throws Exception {
        try (var available = new ServerSocket(0, 1, InetAddress.getLoopbackAddress())) {
            port = available.getLocalPort();
        }
        Path data = directory.resolve("data");
        Path socket = directory.resolve("mysql.sock");
        Path log = directory.resolve("mysql.log");
        var init = new ProcessBuilder("mysqld", "--no-defaults", "--initialize-insecure",
                "--datadir=" + data, "--log-error=" + log).redirectErrorStream(true)
                .redirectOutput(directory.resolve("init.log").toFile()).start();
        if (!init.waitFor(60, TimeUnit.SECONDS)) {
            init.destroyForcibly();
            throw new IOException("MySQL initialization timed out");
        }
        if (init.exitValue() != 0) throw new IOException("MySQL initialization failed");
        server = new ProcessBuilder("mysqld", "--no-defaults", "--datadir=" + data,
                "--socket=" + socket, "--pid-file=" + directory.resolve("mysql.pid"),
                "--bind-address=127.0.0.1", "--port=" + port, "--mysqlx=0", "--skip-log-bin",
                "--log-error=" + log).redirectErrorStream(true)
                .redirectOutput(directory.resolve("server.log").toFile()).start();
        Instant deadline = Instant.now().plus(Duration.ofSeconds(30));
        while (!ready("SELECT 1;")) {
            if (!server.isAlive() || Instant.now().isAfter(deadline)) {
                throw new IOException("Isolated MySQL did not become ready");
            }
            Thread.sleep(100);
        }
        String setup = "CREATE DATABASE webshop_catalogue_test; "
                + "CREATE USER 'webshop_test'@'127.0.0.1' IDENTIFIED BY '" + password + "'; "
                + "GRANT ALL ON webshop_catalogue_test.* TO 'webshop_test'@'127.0.0.1'; "
                + "ALTER USER 'root'@'localhost' IDENTIFIED BY '" + password + "';";
        if (!ready(setup)) throw new IOException("Could not initialize synthetic test database");
    }

    private boolean ready(String sql) throws Exception {
        var client = new ProcessBuilder(List.of("mysql", "--no-defaults", "--protocol=SOCKET",
                "--socket=" + directory.resolve("mysql.sock"), "--user=root"))
                .redirectOutput(ProcessBuilder.Redirect.DISCARD)
                .redirectError(ProcessBuilder.Redirect.DISCARD).start();
        try (var input = client.getOutputStream()) { input.write(sql.getBytes(StandardCharsets.UTF_8)); }
        if (!client.waitFor(5, TimeUnit.SECONDS)) { client.destroyForcibly(); return false; }
        return client.exitValue() == 0;
    }

    String url() {
        return "jdbc:mysql://127.0.0.1:" + port + "/webshop_catalogue_test?sslMode=DISABLED&allowPublicKeyRetrieval=true&connectionTimeZone=UTC";
    }
    String password() { return password; }

    private synchronized void close() {
        if (closed) return;
        closed = true;
        try {
            if (server != null) {
                server.destroy();
                if (!server.waitFor(15, TimeUnit.SECONDS)) {
                    server.destroyForcibly(); server.waitFor(5, TimeUnit.SECONDS);
                }
                if (server.isAlive()) return; // Never remove files beneath a live server.
            }
            try (var paths = Files.walk(directory)) {
                for (var path : paths.sorted(Comparator.reverseOrder()).toList()) Files.deleteIfExists(path);
            }
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
        } catch (IOException ignored) {
            // A leftover synthetic temp directory is safer than touching anything outside it.
        }
    }
}
