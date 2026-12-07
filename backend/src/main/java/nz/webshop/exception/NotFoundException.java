package nz.webshop.exception;

/** A requested record does not exist or is not visible to the caller. */
public class NotFoundException extends RuntimeException {
    public NotFoundException(String message) {
        super(message);
    }
}
