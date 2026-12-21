/* CVM #113. Reduced lip oscillator coupled to a lossy round-trip delay.
 * A positive reflection approximates the nearly harmonic upper bore slots.
 * Ten contiguous control rows at 44100 Hz, two internal steps per sample. */
#include <math.h>
#include "tract.h"

static const double tau = 6.283185307179586;

void trumpet(int count, double rate, const double *controls, double *out,
             const double *face, int rows, int hop, double length_mm,
             double mass_scale, double fold_hz) {
    Tract tract = {0};
    double area[7] = {0};
    double voice_phase = 0;
    double tube[8192] = {0};
    int head = 0;
    double phase = 0, radius = 0, back = 0, dc = 0, mouth = 0, bell = 0;
    const double *lag = controls + count, *air = lag + count;
    const double *lip = air + count, *noise = lip + count;
    const double *edge = noise + count;
    const double *relax = edge + count, *loss = relax + count;
    const double *interrupt = loss + count, *cough = interrupt + count;
    double wind = 0, low = 0;
    double prior = 0, older = 0, filtered = 0, edge_wave = 0;
    const double fs = 2 * rate;
    const double pole = exp(-tau * 3300 / fs);
    for (int i = 0; i < count; i++) {
        double p = air[i];
        if (rows) {
            int row = i / hop;
            int next = row+1 < rows ? row+1 : row;
            double f = (double)(i % hop) / hop;
            for (int a = 0; a < 7; ++a)
                area[a] = (1-f)*face[7*row+a] + f*face[7*next+a];
        }
        /* Subtract the low-frequency delay of the reflection filter. */
        double delay = 2 * lag[i] - pole / (1 - pole);
        int j = (int)delay;
        double frac = delay - j;
        for (int k = 0; k < 2; k++) {
            double reflected = tube[(head - j) & 8191] * (1 - frac)
                             + tube[(head - j - 1) & 8191] * frac;
            back += (1 - pole) * (reflected - back);

            /* Pressure recruits a lip limit cycle. Project the returning
             * wave onto both radial motion and phase, retaining slot pull. */
            double c = cos(phase), s = sin(phase);
            double upstream = 0, aperture_scale = 1;
            if (rows) {
                voice_phase += tau*fold_hz/fs;
                if (voice_phase > tau) voice_phase -= tau;
                /* Voicing enters at the folds. Smaller oral areas transform
                 * a given volume velocity into larger pressure fluctuations. */
                double singing = 0.42*area[6]*p*(sin(voice_phase)+0.24*sin(2*voice_phase));
                singing += 0.95*sqrt(p)*cough[i];
                double reflection = oral_return(&tract, fs*length_mm/1372000., area, singing);
                double coupling = sqrt(420/(90+area[3]));
                upstream = 0.48*tanh(2.7*coupling*reflection);
                aperture_scale = sqrt(area[5]/4.94);
            }
            double target = sqrt(fmax(0, p - 0.005));
            target *= 1 - relax[i];
            radius += ((target - radius) * (180 + 135*p)*mass_scale + 58*back*c) / fs;
            double pull = -44 * back * s / (radius + 0.06);
            phase += (tau * controls[i] + pull) / fs;
            if (phase > tau) phase -= tau;

            /* A rounded lip closure and square-root pressure-flow law.
             * Close off the jet at rest so rarefactions cannot restart it. */
            double x = 0.25 - 0.23*lip[i] + radius * (c + (0.04 + 0.64*p)*sin(2*phase));
            double aperture = 0.5 * (x + sqrt(x*x + 0.00055));
            if (rows) aperture *= 0.65 + 0.35*aperture_scale;
            double dp = fmax(0, p - 0.32*back + upstream);
            double flow = aperture * (sqrt(dp + 0.0001) - 0.01) * (p / (p + 0.004));
            dc += 0.0028 * (flow - dc);
            double jet = (flow - dc) + 0.006 * (0.45 + p) * sqrt(p) * noise[i];
            /* Releasing the lip removes coherent excitation but permits
             * residual airflow. A band-limited jet still excites the bore. */
            wind += 0.115*(noise[i]-wind);
            low += 0.025*(wind-low);
            jet += 0.122*relax[i]*(1-interrupt[i])*sqrt(p)*(1-0.83*loss[i])*(wind-low);
            /* An unsealed lip passes more of the glottal pulse into the cup. */
            jet += 0.56*interrupt[i]*sqrt(p)*upstream;
            if (rows) tract.source = 0.82*jet*sqrt(420/(90+area[3]));
            double forward = 0.54 * (1-loss[i]) * back + 0.68 * jet;
            tube[head] = forward;
            head = (head + 1) & 8191;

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
