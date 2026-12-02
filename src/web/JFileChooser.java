package web;

import java.awt.Component;
import java.awt.Point;
import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Substitui javax.swing.JFileChooser (usado pelo menu Save/Load file do Indev 2010-01-28). */
public class JFileChooser {
	private File selected;
	private ExtFilter filter;
	private final Point loc = new Point(0, 0);

	public JFileChooser() {}

	public void setFileFilter(ExtFilter f) { filter = f; }
	public Point getLocation() { return loc; }
	public void setLocation(int x, int y) { loc.x = x; loc.y = y; }
	public File getSelectedFile() { return selected; }

	public int showOpenDialog(Component c) { return show(false); }
	public int showSaveDialog(Component c) { return show(true); }

	private int show(boolean save) {
		selected = null;
		File d = Saves.dir();
		d.mkdirs();
		List<String> names = new ArrayList<String>();
		String[] all = d.list();
		if (all != null) for (String n : all) if (n.endsWith(".mclevel")) names.add(n);
		Collections.sort(names);
		String f = Saves.ask(filter != null ? filter.description : "Minecraft levels", save, names);
		if (f == null) return 1; // CANCEL_OPTION
		selected = new File(d, f);
		return 0; // APPROVE_OPTION
	}
}
