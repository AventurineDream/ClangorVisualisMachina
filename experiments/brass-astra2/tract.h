/* Four equal-length oral sections, from larynx to teeth. The two traveling
 * waves are pressure times sqrt(area), so each lossless junction is an
 * orthogonal scatter even as the player changes mouth shape. */
typedef struct {
    double line[8][32];
    double source;
    int head;
} Tract;

static double oral_return(Tract *s, double delay, const double *area, double glottal_wave) {
    double w[8];
    int n = (int)delay;
    double frac = delay - n;
    for (int j = 0; j < 8; ++j) {
        double a = s->line[j][(s->head - n) & 31];
        double b = s->line[j][(s->head - n - 1) & 31];
        w[j] = 0.968 * ((1-frac)*a + frac*b);
    }
    /* Even indices propagate toward the teeth. Odd indices return. */
    for (int j = 0; j < 3; ++j) {
        double r = (area[j]-area[j+1]) / (area[j]+area[j+1]);
        double t = sqrt(1-r*r);
        int k = 2*j;
        s->line[k+1][s->head] = r*w[k] + t*w[k+3];
        s->line[k+2][s->head] = t*w[k] - r*w[k+3];
    }
    double glottis = (area[0]-area[4]) / (area[0]+area[4]);
    s->line[0][s->head] = 0.9 * glottis * w[1] + glottal_wave;
    s->line[7][s->head] = 0.73*w[6] - s->source;
    s->head = (s->head + 1) & 31;
    return w[6];
}
