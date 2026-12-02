package com.mojang.minecraft;

import java.nio.ByteBuffer;
import java.nio.IntBuffer;
import org.lwjgl.opengl.GL11;

/** Minimo de GLU para o jogo: gluPickMatrix e gluBuild2DMipmaps (0.0.15a). */
public class GluShim {

	public static void gluPickMatrix(float x, float y, float dx, float dy, IntBuffer vp) {
		int p = vp.position();
		float v0 = vp.get(p), v1 = vp.get(p + 1), v2 = vp.get(p + 2), v3 = vp.get(p + 3);
		if (dx <= 0 || dy <= 0) return;
		GL11.glTranslatef((v2 - 2 * (x - v0)) / dx, (v3 - 2 * (y - v1)) / dy, 0.0f);
		GL11.glScalef(v2 / dx, v3 / dy, 1.0f);
	}

	/** RGBA/UNSIGNED_BYTE: envia o nivel 0 e gera os demais por media 2x2 */
	public static int gluBuild2DMipmaps(int target, int components, int width, int height, int format, int type, ByteBuffer data) {
		int ch = (format == GL11.GL_RGB) ? 3 : 4;
		byte[] cur = new byte[width * height * ch];
		int pos = data.position();
		for (int i = 0; i < cur.length; i++) cur[i] = data.get(pos + i);
		int w = width, h = height, level = 0;
		while (true) {
			ByteBuffer bb = ByteBuffer.allocateDirect(cur.length);
			bb.put(cur);
			bb.flip();
			GL11.glTexImage2D(target, level, components, w, h, 0, format, type, bb);
			if (w == 1 && h == 1) break;
			int nw = Math.max(1, w / 2), nh = Math.max(1, h / 2);
			byte[] next = new byte[nw * nh * ch];
			for (int yy = 0; yy < nh; yy++) {
				for (int xx = 0; xx < nw; xx++) {
					int x0 = Math.min(w - 1, xx * 2), x1 = Math.min(w - 1, xx * 2 + 1);
					int y0 = Math.min(h - 1, yy * 2), y1 = Math.min(h - 1, yy * 2 + 1);
					for (int c = 0; c < ch; c++) {
						int sum = (cur[(y0 * w + x0) * ch + c] & 0xff) + (cur[(y0 * w + x1) * ch + c] & 0xff)
								+ (cur[(y1 * w + x0) * ch + c] & 0xff) + (cur[(y1 * w + x1) * ch + c] & 0xff);
						next[(yy * nw + xx) * ch + c] = (byte) (sum / 4);
					}
				}
			}
			cur = next; w = nw; h = nh; level++;
		}
		return 0;
	}
}
