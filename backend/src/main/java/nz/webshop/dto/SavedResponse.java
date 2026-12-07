package nz.webshop.dto;

public record SavedResponse(boolean saved) {
    public static final SavedResponse SAVED = new SavedResponse(true);
}
