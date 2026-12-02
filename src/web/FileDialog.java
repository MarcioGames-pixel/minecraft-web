package web;

import java.awt.Component;
import java.awt.Dialog;
import java.io.File;
import java.io.FilenameFilter;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Substitui java.awt.FileDialog (nao existe janela nativa no CheerpJ). O nome do arquivo vem de um window.prompt()
 * da pagina; os niveis ficam em /files/.minecraft/saves (armazenamento persistente do navegador).
 */
public class FileDialog {
	public static final int LOAD = 0, SAVE = 1;
	private final String title;
	private final int mode;
	private String dir = Saves.dir().getPath() + File.separator;
	private String file;
	private FilenameFilter filter;

	public FileDialog(Dialog parent, String title, int mode) {
		this.title = title;
		this.mode = mode;
	}

	public void setDirectory(String d) { if (d != null && d.length() > 0) dir = d; }
	public void setFilenameFilter(FilenameFilter f) { filter = f; }
	public void setLocationRelativeTo(Component c) {}
	public String getFile() { return file; }
	public String getDirectory() { return dir; }

	public void setVisible(boolean v) {
		if (!v) return;
		file = null;
		File d = new File(dir);
		d.mkdirs();
		List<String> names = new ArrayList<String>();
		String[] all = d.list();
		if (all != null) for (String n : all) if (filter == null || filter.accept(d, n)) names.add(n);
		Collections.sort(names);
		file = Saves.ask(title, mode == SAVE, names);
	}
}
