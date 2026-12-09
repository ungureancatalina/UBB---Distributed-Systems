package ro.tpjad.cafe.reservation.dto;

import java.util.List;

// raspunsul pt /api/tables: mesele + regulile de care are nevoie pagina (program, pas, durata)
public record TablesResponse(String date, String start, String end, List<?> tables,
                             String opens, String closes, int stepMinutes, int maxMinutes,
                             String firstDate, String lastDate) {
}
