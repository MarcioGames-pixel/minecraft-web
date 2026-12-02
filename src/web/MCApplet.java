package web;

import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;

import net.minecraft.client.MinecraftApplet;

/**
 * Applet de entrada da versao web do Indev. Parametros da pagina:
 *   skin  = data URL PNG 64x32 (opcional)       audio = "0" desliga o som
 *   fresh = "1" apaga os niveis salvos
 * Tudo o mais e o MinecraftApplet original.
 */
public class MCApplet extends MinecraftApplet {
	private static final long serialVersionUID = 1L;
	private static boolean started;

	public void init() {
		try {
			// niveis, opcoes e capturas vao para /files (armazenamento persistente do navegador)
			System.setProperty("user.home", "/files");
		} catch (Throwable t) { t.printStackTrace(); }
		try {
			SoundSystem.enabled = !"0".equals(getParameter("audio"));
			if (!SoundSystem.enabled) System.out.println("[mc] som do jogo desligado");
			String skin = getParameter("skin");
			if (skin != null && skin.startsWith("data:")) {
				int c = skin.indexOf(',');
				if (c > 0) {
					Res.skin = java.util.Base64.getDecoder().decode(skin.substring(c + 1).trim());
					System.out.println("[mc] skin personalizada: " + Res.skin.length + " bytes");
				}
			}
			if ("1".equals(getParameter("fresh"))) {
				File[] fs = Saves.dir().listFiles();
				if (fs != null) for (File f : fs) f.delete();
				System.out.println("[mc] niveis salvos apagados (mundo novo)");
			}
		} catch (Throwable t) { t.printStackTrace(); }
		super.init();
	}

	public void start() {
		super.start();
		synchronized (MCApplet.class) {
			if (started) return;
			started = true;
		}
		if (!SoundSystem.enabled) return;
		Thread t = new Thread(new Runnable() { public void run() { registerSounds(); } }, "mc-sounds");
		t.setDaemon(true);
		t.start();
	}

	/** Registra os passos embutidos no registro de sons do jogo (o download de minecraft.net nao existe mais). */
	private void registerSounds() {
		try {
			Object game = null;
			for (Field f : MinecraftApplet.class.getDeclaredFields()) {
				if (f.getType().getName().equals("net.minecraft.client.d")) { f.setAccessible(true); game = f.get(this); }
			}
			if (game == null) { System.out.println("[mc] jogo nao encontrado; sem sons"); return; }
			Object holder = null;
			Method reg = null;
			for (int i = 0; i < 240 && holder == null; i++) {
				for (Field f : game.getClass().getDeclaredFields()) {
					Class<?> ty = f.getType();
					boolean snd = false;
					for (Field g : ty.getDeclaredFields()) if (g.getType() == SoundSystem.class) snd = true;
					if (!snd) continue;
					f.setAccessible(true);
					holder = f.get(game);
					if (holder != null) {
						for (Method m : ty.getDeclaredMethods()) {
							Class<?>[] p = m.getParameterTypes();
							if (m.getName().equals("a") && p.length == 2 && p[0] == String.class && p[1] == File.class) reg = m;
						}
					}
				}
				if (holder == null) Thread.sleep(500);
			}
			if (holder == null || reg == null) { System.out.println("[mc] registro de sons nao encontrado; sem sons"); return; }
			reg.setAccessible(true);
			String[] kinds = { "grass", "gravel", "stone", "wood", "cloth" };
			int n = 0;
			for (String k : kinds) {
				for (int i = 1; i <= 4; i++) {
					reg.invoke(holder, "step/" + k + i + ".ogg", new File("/files/sounds/step/" + k + i + ".ogg"));
					n++;
				}
			}
			System.out.println("[mc] " + n + " sons de passos registrados");
		} catch (Throwable t) {
			t.printStackTrace();
		}
	}
}
