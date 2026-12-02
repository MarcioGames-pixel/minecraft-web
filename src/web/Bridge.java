package web;

import java.nio.ByteBuffer;
import java.nio.charset.Charset;

/** Pontes Java -> JavaScript (implementadas em cheerpj-natives/natives-v28/lwjgl.js). */
public final class Bridge {
	private Bridge() {}

	private static final Charset UTF8 = Charset.forName("UTF-8");
	private static boolean audioBroken;
	private static final ByteBuffer IN = ByteBuffer.allocateDirect(8192);
	private static final ByteBuffer OUT = ByteBuffer.allocateDirect(1024);

	/** WebAudio: toca (ou reaproveita, se len == 0) o PCM 16-bit estereo big-endian 44100 Hz de id. */
	static native void nPlay(int id, ByteBuffer pcm, int len, float vol, float pitch, float pan);

	/** window.prompt(): entrada = "titulo\nlista\npadrao" (UTF-8); saida = texto digitado. Retorna o tamanho, ou -1 se cancelado. */
	static native int nPrompt(ByteBuffer in, int inLen, ByteBuffer out, int outMax);

	/** pcm == null reaproveita o que o navegador ja guardou para id. */
	static void play(int id, ByteBuffer pcm, int len, float vol, float pitch, float pan) {
		if (audioBroken) return;
		try {
			nPlay(id, pcm, len, vol, pitch, pan);
		} catch (Throwable t) {
			audioBroken = true; // sem ponte JS: segue em silencio, sem derrubar o jogo
			t.printStackTrace();
		}
	}

	/** Pergunta uma linha de texto ao jogador. null = cancelou. */
	public static synchronized String prompt(String title, String list, String def) {
		try {
			byte[] b = (title + "\n" + list + "\n" + def).getBytes(UTF8);
			if (b.length > IN.capacity()) {
				byte[] c = new byte[IN.capacity()];
				System.arraycopy(b, 0, c, 0, c.length);
				b = c;
			}
			IN.clear();
			IN.put(b);
			IN.flip();
			OUT.clear();
			int n = nPrompt(IN, b.length, OUT, OUT.capacity());
			if (n < 0) return null;
			byte[] r = new byte[n];
			OUT.position(0);
			OUT.get(r, 0, n);
			return new String(r, UTF8);
		} catch (Throwable t) {
			t.printStackTrace();
			return null;
		}
	}
}
