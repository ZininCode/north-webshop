package nz.webshop.exception;

/** The request is well-formed but breaks a business rule. */
public class InvalidRequestException extends RuntimeException {
    public InvalidRequestException(String message) {
        super(message);
    }
}
