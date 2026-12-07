package nz.webshop.exception;

import jakarta.validation.ConstraintViolationException;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.authorization.AuthorizationDeniedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.HandlerMethodValidationException;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

/** Turns exceptions into RFC 9457 problem responses without exposing internal details. */
@RestControllerAdvice
public class ApiExceptionHandler {
    @ExceptionHandler(NotFoundException.class)
    ProblemDetail notFound(NotFoundException exception) {
        return problem(HttpStatus.NOT_FOUND, exception.getMessage());
    }

    @ExceptionHandler(ConflictException.class)
    ProblemDetail conflict(ConflictException exception) {
        return problem(HttpStatus.CONFLICT, exception.getMessage());
    }

    @ExceptionHandler(InvalidRequestException.class)
    ProblemDetail invalidRequest(InvalidRequestException exception) {
        return problem(HttpStatus.BAD_REQUEST, exception.getMessage());
    }

    @ExceptionHandler(UnauthorizedException.class)
    ProblemDetail unauthorized(UnauthorizedException exception) {
        return problem(HttpStatus.UNAUTHORIZED, exception.getMessage());
    }

    /** Raised by @PreAuthorize on AdminController for signed-in customers without the admin role. */
    @ExceptionHandler(AuthorizationDeniedException.class)
    ProblemDetail notAdministrator() {
        return problem(HttpStatus.FORBIDDEN, "Administrator access required.");
    }

    @ExceptionHandler({ConstraintViolationException.class, MethodArgumentTypeMismatchException.class,
            HandlerMethodValidationException.class})
    ProblemDetail invalidParameters() {
        return problem(HttpStatus.BAD_REQUEST, "Invalid catalogue parameters.");
    }

    @ExceptionHandler({MethodArgumentNotValidException.class, HttpMessageNotReadableException.class})
    ProblemDetail invalidBody() {
        return problem(HttpStatus.BAD_REQUEST, "Check the submitted fields and quantities.");
    }

    @ExceptionHandler(DataIntegrityViolationException.class)
    ProblemDetail constraintViolation() {
        return problem(HttpStatus.CONFLICT,
                "This change conflicts with existing records. Referenced products/categories cannot be deleted.");
    }

    @ExceptionHandler(ConcurrencyFailureException.class)
    ProblemDetail concurrentChange() {
        return problem(HttpStatus.CONFLICT, "A concurrent change occurred. Retry with the same checkout key.");
    }

    private static ProblemDetail problem(HttpStatus status, String detail) {
        return ProblemDetail.forStatusAndDetail(status, detail);
    }
}
