package nz.webshop.service;

import java.sql.Connection;
import java.time.Duration;
import java.util.concurrent.*;
import javax.sql.DataSource;
import jakarta.annotation.PreDestroy;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.availability.ApplicationAvailability;
import org.springframework.boot.availability.ReadinessState;
import org.springframework.stereotype.Service;

@Service
public class HealthService {
    private final DataSource database;
    private final ApplicationAvailability availability;
    private final Duration timeout;
    // No queue: overlapping probes fail closed instead of consuming more database connections.
    private final ExecutorService worker = new ThreadPoolExecutor(1, 1, 0, TimeUnit.MILLISECONDS,
            new SynchronousQueue<>(), task -> {
                var thread = new Thread(task, "webshop-readiness");
                thread.setDaemon(true);
                return thread;
            }, new ThreadPoolExecutor.AbortPolicy());

    @Autowired
    public HealthService(DataSource database, ApplicationAvailability availability) {
        this(database, availability, Duration.ofSeconds(2));
    }

    HealthService(DataSource database, ApplicationAvailability availability, Duration timeout) {
        this.database = database;
        this.availability = availability;
        this.timeout = timeout;
    }

    public boolean isReady() {
        if (availability.getReadinessState() != ReadinessState.ACCEPTING_TRAFFIC) return false;
        Future<Boolean> check;
        try {
            check = worker.submit(() -> {
                try (Connection connection = database.getConnection()) {
                    // Connector/J performs a server ping, rather than only testing local socket state.
                    return connection.isValid(1);
                }
            });
        } catch (RejectedExecutionException exception) {
            return false;
        }
        try {
            return check.get(timeout.toMillis(), TimeUnit.MILLISECONDS)
                    && availability.getReadinessState() == ReadinessState.ACCEPTING_TRAFFIC;
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            return false;
        } catch (ExecutionException | TimeoutException exception) {
            return false;
        } finally {
            check.cancel(true);
        }
    }

    @PreDestroy
    public void close() {
        worker.shutdownNow();
    }
}
