// Lanczos3: same order of operations as image 0.25.10, one f32 row at a time.
use image::{ImageBuffer, Pixel};
fn sinc(t: f32) -> f32 {
    let a = t * std::f32::consts::PI;
    if t == 0. {
        1.
    } else {
        a.sin() / a
    }
}
fn weights(i: u32, src: u32, dst: u32) -> (usize, Vec<f32>) {
    let r = src as f32 / dst as f32;
    let s = r.max(1.);
    let p = (i as f32 + 0.5) * r;
    let start = ((p - 3. * s).floor() as u32).min(src - 1);
    let end = ((p + 3. * s).ceil() as u32).clamp(start + 1, src);
    let mut sum = 0.;
    let mut v: Vec<_> = (start..end)
        .map(|j| {
            let x = (j as f32 - (p - 0.5)) / s;
            let a = if x.abs() < 3. {
                sinc(x) * sinc(x / 3.)
            } else {
                0.
            };
            sum += a;
            a
        })
        .collect();
    for a in &mut v {
        *a /= sum
    }
    (start as usize, v)
}
pub fn resize<P: Pixel<Subpixel = u8> + 'static>(
    src: &ImageBuffer<P, Vec<u8>>,
    width: u32,
    height: u32,
) -> ImageBuffer<P, Vec<u8>> {
    let (w, h) = src.dimensions();
    if (w, h) == (width, height) {
        return src.clone();
    }
    let c = P::CHANNEL_COUNT as usize;
    let stride = w as usize * c;
    let mut tmp = vec![0f32; stride];
    let mut dst = ImageBuffer::<P, Vec<u8>>::new(width, height);
    let wx: Vec<_> = (0..width).map(|x| weights(x, w, width)).collect();
    for (y, row) in dst
        .as_mut()
        .chunks_exact_mut(width as usize * c)
        .enumerate()
    {
        let (top, wy) = weights(y as u32, h, height);
        tmp.fill(0.);
        for (line, f) in src.as_raw()[top * stride..].chunks_exact(stride).zip(wy) {
            for (v, &byte) in tmp.iter_mut().zip(line) {
                *v += byte as f32 * f;
            }
        }
        for (pixel, (left, cols)) in row.chunks_exact_mut(c).zip(&wx) {
            let mut sums = [0f32; 4];
            for (line, &f) in tmp[left * c..].chunks_exact(c).zip(cols) {
                for (sum, &v) in sums.iter_mut().zip(line) {
                    *sum += v * f;
                }
            }
            for (byte, f) in pixel.iter_mut().zip(sums) {
                *byte = f.clamp(0., 255.).round() as u8;
            }
        }
    }
    dst
}
#[test]
fn matches_reference() {
    use image::{imageops, Rgba, RgbaImage};
    for (w, h) in [(1, 1), (32, 49), (137, 123), (511, 257)] {
        let img = RgbaImage::from_fn(w, h, |x, y| {
            Rgba([
                (x * 57 + y) as u8,
                (y * 89 + x) as u8,
                (x * y) as u8,
                (x + y * 31) as u8,
            ])
        });
        for (a, b) in [
            (1, 1),
            (w * 2, h * 2),
            (w * 3 / 4 + 1, h * 3 / 4 + 1),
            (19, 16),
        ] {
            let expected = imageops::resize(&img, a, b, imageops::FilterType::Lanczos3);
            assert!(expected == resize(&img, a, b), "{w}x{h} -> {a}x{b}");
        }
    }
}
