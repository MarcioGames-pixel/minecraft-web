package web;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.URL;
import java.nio.ByteBuffer;
import java.util.HashMap;
import java.util.Map;

/**
 * Substitui paulscode.sound.SoundSystem (precisa de OpenAL, que o CheerpJ nao tem). Mantem as fontes que o jogo cria e
 * entrega os sons para o WebAudio (Bridge.nPlay). So existem os 20 passos originais em /mcsnd/*.raw.
 */
public class SoundSystem {
	public static volatile boolean enabled = true;

	private static final class Src {
		String name;
		float x, y, z, vol = 1f, pitch = 1f;
		int att;
		float rolloff = 16f;
	}

	private final Map<String, Src> sources = new HashMap<String, Src>();
	private final Map<String, Integer> ids = new HashMap<String, Integer>();
	private final Map<String, ByteBuffer> pcm = new HashMap<String, ByteBuffer>();
	private final Map<String, Boolean> missing = new HashMap<String, Boolean>();
	private final java.util.Set<Integer> sent = new java.util.HashSet<Integer>();
	private float lx, ly, lz, ax, ay, az = -1f, ux, uy = 1f, uz;
	private float master = 1f;

	public SoundSystem() {}

	public void newSource(boolean priority, String id, URL url, String filename, boolean loop,
			float x, float y, float z, int attModel, float rolloff) {
		Src s = new Src();
		s.name = key(filename);
		s.x = x; s.y = y; s.z = z; s.att = attModel; s.rolloff = rolloff;
		synchronized (sources) {
			if (sources.size() > 256) sources.clear();
			sources.put(id, s);
		}
	}

	public void newStreamingSource(boolean priority, String id, URL url, String filename, boolean loop,
			float x, float y, float z, int attModel, float rolloff) {
		// musica em streaming: a pagina toca music/*.ogg; nada aqui
	}

	public void backgroundMusic(String id, URL url, String filename, boolean loop) {}

	public void setPitch(String id, float p) { Src s = get(id); if (s != null) s.pitch = p; }
	public void setVolume(String id, float v) { Src s = get(id); if (s != null) s.vol = v; }
	public void setMasterVolume(float v) { master = v; }
	public void setListenerPosition(float x, float y, float z) { lx = x; ly = y; lz = z; }
	public void setListenerOrientation(float fx, float fy, float fz, float upx, float upy, float upz) {
		ax = fx; ay = fy; az = fz; ux = upx; uy = upy; uz = upz;
	}
	public void stop(String id) {}
	public boolean playing(String id) { return false; }
	public void cleanup() { synchronized (sources) { sources.clear(); } }

	private Src get(String id) { synchronized (sources) { return sources.get(id); } }

	/** "step/grass3.ogg" -> "step.grass.3" (nome do .raw em /mcsnd) */
	private static String key(String filename) {
		if (filename == null) return "";
		String n = filename.replace('\\', '/');
		int sl = n.lastIndexOf("sound/");
		if (sl >= 0) n = n.substring(sl + 6);
		int dot = n.lastIndexOf('.');
		if (dot > 0) n = n.substring(0, dot);
		int e = n.length();
		while (e > 0 && Character.isDigit(n.charAt(e - 1))) e--;
		String base = n.substring(0, e).replace('/', '.');
		String num = n.substring(e);
		return num.length() == 0 ? base : base + "." + num;
	}

	public void play(String id) {
		if (!enabled) return;
		Src s = get(id);
		if (s == null || s.name.length() == 0) return;
		float gain = s.vol * master;
		float pan = 0f;
		if (s.att != 0) {
			float dx = s.x - lx, dy = s.y - ly, dz = s.z - lz;
			float d = (float) Math.sqrt(dx * dx + dy * dy + dz * dz);
			float max = s.rolloff > 0 ? s.rolloff : 16f;
			if (s.att == 2) gain *= Math.max(0f, 1f - d / max);
			else gain *= 1f / (1f + d / 4f);
			if (d > 0.001f) {
				// direita do ouvinte = frente x cima
				float rx = ay * uz - az * uy, ry = az * ux - ax * uz, rz = ax * uy - ay * ux;
				float rl = (float) Math.sqrt(rx * rx + ry * ry + rz * rz);
				if (rl > 0.0001f) pan = Math.max(-1f, Math.min(1f, (dx * rx + dy * ry + dz * rz) / (d * rl))) * 0.8f;
			}
		}
		if (gain <= 0.01f) return;
		if (gain > 1f) gain = 1f;
		ByteBuffer b;
		Integer num;
		synchronized (pcm) {
			if (missing.containsKey(s.name)) return;
			b = pcm.get(s.name);
			if (b == null) {
				byte[] data = load(s.name);
				if (data == null) { missing.put(s.name, Boolean.TRUE); return; }
				b = ByteBuffer.allocateDirect(data.length);
				b.put(data);
				b.flip();
				pcm.put(s.name, b);
				ids.put(s.name, Integer.valueOf(ids.size() + 1));
			}
			num = ids.get(s.name);
		}
		int n = num.intValue();
		boolean first = sent.add(Integer.valueOf(n));
		b.position(0);
		Bridge.play(n, first ? b : null, first ? b.limit() : 0, gain, s.pitch, pan);
	}

	private static byte[] load(String name) {
		try {
			InputStream in = SoundSystem.class.getResourceAsStream("/mcsnd/" + name + ".raw");
			if (in == null) return null;
			ByteArrayOutputStream o = new ByteArrayOutputStream();
			byte[] t = new byte[4096];
			int r;
			while ((r = in.read(t)) > 0) o.write(t, 0, r);
			in.close();
			return o.toByteArray();
		} catch (Throwable e) {
			return null;
		}
	}
}
