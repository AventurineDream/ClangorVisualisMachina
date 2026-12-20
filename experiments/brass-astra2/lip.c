/* CVM #113. Reduced lip oscillator coupled to a lossy round-trip delay.
 * A positive reflection approximates the nearly harmonic upper bore slots.
 * Six contiguous control rows at 44100 Hz, two internal steps per sample. */
#include <math.h>

static const double tau = 6.283185307179586;

void trumpet(int count, double rate, const double *controls, double *out) {
    double tube[2048] = {0};
    int head = 0;
    double phase = 0, radius = 0, back = 0, dc = 0, mouth = 0, bell = 0;
    const double *lag = controls + count, *air = lag + count;
    const double *lip = air + count, *noise = lip + count;
    const double *edge = noise + count;
    double prior = 0, older = 0, filtered = 0, edge_wave = 0;
    const double fs = 2 * rate;
    const double pole = exp(-tau * 3300 / fs);
    for (int i = 0; i < count; i++) {
        double p = air[i];
        /* Subtract the low-frequency delay of the reflection filter. */
        double delay = 2 * lag[i] - pole / (1 - pole);
        int j = (int)delay;
        double frac = delay - j;
        for (int k = 0; k < 2; k++) {
            double reflected = tube[(head - j) & 2047] * (1 - frac)
                             + tube[(head - j - 1) & 2047] * frac;
            back += (1 - pole) * (reflected - back);

            /* Pressure recruits a lip limit cycle. Project the returning
             * wave onto both radial motion and phase, retaining slot pull. */
            double c = cos(phase), s = sin(phase);
            double target = sqrt(fmax(0, p - 0.005));
            radius += ((target - radius) * (180 + 135*p) + 58*back*c) / fs;
            double pull = -44 * back * s / (radius + 0.06);
            phase += (tau * controls[i] + pull) / fs;
            if (phase > tau) phase -= tau;

            /* A rounded lip closure and square-root pressure-flow law.
             * Close off the jet at rest so rarefactions cannot restart it. */
            double x = 0.25 - 0.23*lip[i] + radius * (c + (0.04 + 0.64*p)*sin(2*phase));
            double aperture = 0.5 * (x + sqrt(x*x + 0.00055));
            double dp = fmax(0, p - 0.32*back);
            double flow = aperture * (sqrt(dp + 0.0001) - 0.01) * (p / (p + 0.004));
            dc += 0.0028 * (flow - dc);
            double jet = (flow - dc) + 0.006 * (0.45 + p) * sqrt(p) * noise[i];
            double forward = 0.54 * back + 0.68 * jet;
            tube[head] = forward;
            head = (head + 1) & 2047;

            /* Cup loss, rising bell radiation and a bounded approximation
             * to the sharpening of the wavefront at high playing pressure. */
            mouth += 0.35 * (forward - mouth);
            bell += 0.118 * (mouth - bell);
            double radiated = mouth - bell;
            /* A moving breath changes the sharpness of compression peaks.
             * Take the negative second difference of signed-square pressure,
             * rolling off jet hiss with two poles. Keep this term outside
             * the bore feedback so it cannot pull the lip oscillator. */
            double square = radiated*fabs(radiated);
            double curvature = 2*prior - square - older;
            older = prior;
            prior = square;
            filtered += 0.44*(curvature-filtered);
            edge_wave += 0.44*(filtered-edge_wave);
            radiated += 58.0*edge[i]*edge_wave/(p+0.22);
            radiated *= 1 + 5.2*p*p*fabs(radiated);
            out[2*i + k] = 0.285 * tanh(1.52*radiated);
        }
    }
}
