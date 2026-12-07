package nz.webshop.exception;

/** The request clashes with the current state, such as insufficient stock or a stale edit. */
public class ConflictException extends RuntimeException {
    public ConflictException(String message) {
        super(message);
    }
}
