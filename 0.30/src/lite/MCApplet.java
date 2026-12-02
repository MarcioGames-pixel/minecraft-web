package com.mojang.minecraft;

import java.io.File;

/** Applet minimo para as versoes antigas (0.0.15a - 0.24): so le os parametros audio/fresh. Sem reflexao, sem threads. */
public class MCApplet extends MinecraftApplet {
	private static final long serialVersionUID = 1L;
	static final String LEVEL = "/files/level.dat";
	static volatile boolean audioOn = true;

	public void init() {
		audioOn = !"0".equals(getParameter("audio"));
		System.out.println("[mc] MCApplet.init (versao antiga, applet minimo)");
		try {
			if ("1".equals(getParameter("fresh"))) {
				new File(LEVEL).delete();
				System.out.println("[mc] mundo salvo apagado (mundo novo)");
			}
		} catch (Throwable t) {
			t.printStackTrace();
		}
		super.init();
	}
}
