package nz.webshop.service;

import java.sql.Connection;
import java.sql.SQLException;
import java.time.Duration;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import javax.sql.DataSource;
import nz.webshop.controller.HealthController;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.availability.ApplicationAvailability;
import org.springframework.boot.availability.ReadinessState;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class HealthServiceTest {
    private final DataSource database = mock(DataSource.class);
    private final ApplicationAvailability availability = mock(ApplicationAvailability.class);
    private final Connection connection = mock(Connection.class);
    private HealthService health;

    @BeforeEach
    void setup() {
        when(availability.getReadinessState()).thenReturn(ReadinessState.ACCEPTING_TRAFFIC);
        health = new HealthService(database, availability);
    }

    @AfterEach
    void cleanup() {
        health.close();
    }

    @Test
    void validatesDatabaseWithFiniteTimeoutAndClosesConnection() throws Exception {
        when(database.getConnection()).thenReturn(connection);
        when(connection.isValid(1)).thenReturn(true);
        assertThat(health.isReady()).isTrue();
        verify(connection).isValid(1);
        verify(connection).close();
    }

    @Test
    void invalidConnectionIsUnhealthyAndClosed() throws Exception {
        when(database.getConnection()).thenReturn(connection);
        when(connection.isValid(1)).thenReturn(false);
        assertThat(health.isReady()).isFalse();
        verify(connection).close();
    }

    @Test
    void databaseFailureDoesNotEscape() throws Exception {
        when(database.getConnection()).thenThrow(new SQLException("synthetic sensitive connection details"));
        var response = new HealthController(health).health();
        assertThat(response.getStatusCode().value()).isEqualTo(503);
        assertThat(response.getBody()).containsExactly(entry("status", "DOWN"));
        assertThat(response.getHeaders().getCacheControl()).isEqualTo("no-store");
    }

    @Test
    void validationFailureDoesNotEscapeAndClosesConnection() throws Exception {
        when(database.getConnection()).thenReturn(connection);
        when(connection.isValid(1)).thenThrow(new SQLException("synthetic private server details"));
        assertThat(health.isReady()).isFalse();
        verify(connection).close();
    }

    @Test
    void refusingTrafficDoesNotTouchDatabase() {
        when(availability.getReadinessState()).thenReturn(ReadinessState.REFUSING_TRAFFIC);
        assertThat(health.isReady()).isFalse();
        verifyNoInteractions(database);
    }

    @Test
    void readinessLostDuringDatabaseCheckFailsClosed() throws Exception {
        when(database.getConnection()).thenReturn(connection);
        when(connection.isValid(1)).thenReturn(true);
        when(availability.getReadinessState()).thenReturn(ReadinessState.ACCEPTING_TRAFFIC, ReadinessState.REFUSING_TRAFFIC);
        assertThat(health.isReady()).isFalse();
    }

    @Test
    void blockedAcquisitionHasDeadlineAndDoesNotAccumulateWorkers() throws Exception {
        assertBoundedCheck(false);
    }

    @Test
    void blockedValidationHasDeadlineAndDoesNotAccumulateWorkers() throws Exception {
        assertBoundedCheck(true);
    }

    private void assertBoundedCheck(boolean blockValidation) throws Exception {
        health.close();
        health = new HealthService(database, availability, Duration.ofMillis(100));
        var entered = new CountDownLatch(1);
        var release = new CountDownLatch(1);
        org.mockito.stubbing.Answer<Object> blocked = invocation -> {
            entered.countDown();
            // Deliberately model a driver that ignores cancellation until it finishes.
            boolean interrupted = false;
            try {
                while (true) {
                    try {
                        if (!release.await(5, TimeUnit.SECONDS)) throw new SQLException("test release timed out");
                        return blockValidation ? true : connection;
                    } catch (InterruptedException exception) { interrupted = true; }
                }
            } finally {
                if (interrupted) Thread.currentThread().interrupt();
            }
        };
        if (blockValidation) {
            when(database.getConnection()).thenReturn(connection);
            when(connection.isValid(1)).thenAnswer(blocked);
        } else {
            when(database.getConnection()).thenAnswer(blocked);
        }
        try {
            assertThat(org.junit.jupiter.api.Assertions.assertTimeoutPreemptively(Duration.ofSeconds(2), health::isReady)).isFalse();
            assertThat(entered.await(1, TimeUnit.SECONDS)).isTrue();
            for (int i = 0; i < 10; i++) assertThat(health.isReady()).isFalse();
            verify(database, times(1)).getConnection();
        } finally {
            release.countDown();
        }
        verify(connection, timeout(2000)).close();
    }

    @Test
    void interruptedCallerFailsClosedAndPreservesInterrupt() {
        Thread.currentThread().interrupt();
        try {
            assertThat(health.isReady()).isFalse();
            assertThat(Thread.currentThread().isInterrupted()).isTrue();
        } finally {
            Thread.interrupted();
        }
    }

    @Test
    void stoppedProbeFailsClosed() {
        health.close();
        assertThat(health.isReady()).isFalse();
        verifyNoInteractions(database);
    }
}
