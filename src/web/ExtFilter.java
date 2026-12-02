package web;

/** Substitui javax.swing.filechooser.FileNameExtensionFilter / FileFilter (so carrega o nome). */
public class ExtFilter {
	public final String description;
	public final String[] extensions;

	public ExtFilter(String description, String[] extensions) {
		this.description = description;
		this.extensions = extensions;
	}
}
