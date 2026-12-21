/* Isolated tenor experiment. Pitch-guided cone modes carry the reed's
 * pressure oscillation. No trumpet oscillator or trumpet radiation here. */
#include <math.h>
#include "tract.h"

void tenor(int count, double rate, const double *controls, const double *face,
           int hop, double length_mm, double fold_hz, double lip_mm,
           double reed_hz, double closure, double *out) {
    const double tau = 6.283185307179586, fs = 2*rate;
    const double *pressure = controls + count, *noise = pressure + count;
    const double *interrupt=noise+count, *cough=interrupt+count;
    double delay[2048] = {0};
    int head = 0;
    Tract tract = {0};
    double phase=0, voice_phase=0, reflected=0, reed=0, speed=0;
    double envelope=0, mean=0, bell=0, smooth=0;
    double omega=tau*reed_hz/fs;
    for (int i=0;i<count;++i) {
        int row=i/hop, next=row+1;
        if (next*hop>=count) next=row;
        double f=(double)(i%hop)/hop, area[7];
        for (int j=0;j<7;++j)
            area[j]=(1-f)*face[7*row+j]+f*face[7*next+j];
        double p=pressure[i];
        double lag=fs/controls[i]-3.0;
        int j=(int)lag;
        double frac=lag-j;
        for (int k=0;k<2;++k) {
            double echo=(1-frac)*delay[(head-j)&2047]+frac*delay[(head-j-1)&2047];
            reflected+=.25*(echo-reflected);
            voice_phase+=tau*fold_hz/fs;
            if (voice_phase>tau) voice_phase-=tau;
            double singing=.4*area[6]*p*(sin(voice_phase)+.24*sin(2*voice_phase));
            singing+=.95*sqrt(p)*cough[i];
            double upstream=oral_return(&tract,fs*length_mm/1372000.,area,singing);
            phase+=tau*controls[i]/fs;
            if (phase>tau) phase-=tau;
            /* A guided first cone mode provides the pressure swing. Opening
             * against that mode uses a damped cane spring under the lower lip. */
            envelope+=(sqrt(fmax(0,p-.06))*(1-interrupt[i])-envelope)*(.0026*sqrt(8/lip_mm));
            double mode=envelope*sqrt(p)*(1.12*sin(phase)+.19*sin(2*phase+.8));
            double dp=p+.39*tanh(2*upstream)-mode-.24*reflected;
            speed+=omega*(dp/closure-reed-(.38+.043*lip_mm)*speed);
            reed+=omega*speed;
            double gap=fmax(0,1-reed);
            double stream=gap*copysign(sqrt(fabs(dp)),dp)*p/(p+.035);
            mean+=.003*(stream-mean);
            double jet=(stream-mean)*(.35+1.05*p)+.018*sqrt(p)*noise[i];
            /* As the jaw slackens the tract can drive the cone directly. */
            jet+=.32*interrupt[i]*sqrt(p)*upstream;
            tract.source=.62*jet;
            double wave=.58*reflected+.64*jet;
            delay[head]=wave;
            head=(head+1)&2047;
            /* Loss at the bell and tone holes, and a little radiated reed sound. */
            smooth+=.28*(wave-.60*mode-smooth);
            bell+=.058*(smooth-bell);
            out[2*i+k]=.28*tanh(2.1*(smooth-bell));
        }
    }
}
