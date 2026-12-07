package nz.webshop.exception;

/** The signed-in session does not belong to a usable customer account. */
public class UnauthorizedException extends RuntimeException {
    public UnauthorizedException(String message) {
        super(message);
    }
}
