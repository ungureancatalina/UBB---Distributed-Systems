package ro.tpjad.cafe.catalog.dto;

// raspunsul trimis la wildfly dupa ce am tinut un exemplar
public record HoldResponse(int gameId, String gameName, String slot, String code, int remainingCopies) {
}
