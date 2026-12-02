package web;

import java.io.File;
import java.util.List;

final class Saves {
	private Saves() {}

	static File dir() {
		return new File(new File(System.getProperty("user.home", "/files"), ".minecraft"), "saves");
	}

	/** Pergunta o nome do nivel; devolve o nome do arquivo (com .mclevel) ou null se cancelado. */
	static String ask(String title, boolean save, List<String> existing) {
		StringBuilder list = new StringBuilder();
		for (String n : existing) {
			if (list.length() > 0) list.append(", ");
			list.append(n.endsWith(".mclevel") ? n.substring(0, n.length() - 8) : n);
		}
		String head = (save ? "Salvar nivel" : "Carregar nivel") + "  [" + title + "]";
		String hint = list.length() == 0 ? (save ? "(nenhum salvo ainda)" : "(nenhum nivel salvo)") : "Salvos neste navegador: " + list;
		String def = save ? "mundo" : (existing.isEmpty() ? "" : strip(existing.get(0)));
		if (!save && existing.isEmpty()) {
			Bridge.prompt(head, hint, "");
			return null;
		}
		String r = Bridge.prompt(head, hint, def);
		if (r == null) return null;
		r = r.trim().replaceAll("[^A-Za-z0-9 _.\\-]", "_");
		if (r.length() == 0) return null;
		if (r.endsWith(".mclevel")) r = r.substring(0, r.length() - 8);
		String f = r + ".mclevel";
		if (!save && !existing.contains(f)) {
			Bridge.prompt("Nivel nao encontrado: " + r, hint, "");
			return null;
		}
		return f;
	}

	private static String strip(String n) { return n.endsWith(".mclevel") ? n.substring(0, n.length() - 8) : n; }
}
