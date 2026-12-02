package web;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

/**
 * FileOutputStream que guarda tudo na memoria e grava o arquivo de uma vez em close().
 * O armazenamento persistente do CheerpJ (/files) trava com milhares de escritas pequenas (o GZIP do nivel faz isso).
 */
final class MemOut extends FileOutputStream {
	private final ByteArrayOutputStream buf = new ByteArrayOutputStream(1 << 16);
	private boolean closed;

	MemOut(File f) throws IOException {
		super(f);
	}

	public void write(int b) { buf.write(b); }

	public void write(byte[] b) { buf.write(b, 0, b.length); }

	public void write(byte[] b, int off, int len) { buf.write(b, off, len); }

	public void flush() {}

	public void close() throws IOException {
		if (closed) return;
		closed = true;
		byte[] all = buf.toByteArray();
		super.write(all, 0, all.length);
		super.flush();
		super.close();
	}
}
