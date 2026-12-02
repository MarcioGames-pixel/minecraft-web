package web;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;

/**
 * Pontos de entrada chamados pelo bytecode do jogo (substituem Class.getResourceAsStream e new FileOutputStream(File)).
 */
public final class Res {
	private Res() {}

	/** PNG 64x32 enviado pela pagina (parametro "skin"), ou null para a skin padrao. */
	public static volatile byte[] skin;

	public static InputStream open(Class c, String name) {
		byte[] s = skin;
		if (s != null && name != null && name.endsWith("char.png") && !name.endsWith("2char.png")) {
			return new ByteArrayInputStream(s);
		}
		return c.getResourceAsStream(name);
	}

	public static FileOutputStream out(File f) throws IOException {
		File p = f.getParentFile();
		if (p != null && !p.exists()) p.mkdirs();
		return new MemOut(f);
	}
}
