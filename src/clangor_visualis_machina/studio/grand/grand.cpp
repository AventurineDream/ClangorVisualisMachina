// Vesper with Vincent, CVM #109. Shared by the original study and Studio.
// The two state coordinates are sqrt(modal mass) times velocity and
// angular frequency times displacement. Thus a rotation preserves energy.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
constexpr double tau = 6.283185307179586;
constexpr double rate = 48000;
constexpr double dt = 1 / rate;
struct Mode {
  double x = 0, v = 0, hc, hs, c, s, gain, felt, bridge, pickup, left;
  Mode(double hz, double loss, double hit, double end, double out, double pan)
      : hc(std::cos(tau * hz * dt / 6)), hs(std::sin(tau * hz * dt / 6)),
        c(std::cos(tau * hz * dt)), s(std::sin(tau * hz * dt)),
        gain(std::exp(-loss * dt)), felt(hit), bridge(end), pickup(out),
        left(pan) {}
  void step(double damp) {
    const double old = x, r = gain * damp;
    x = r * (s * v + c * old);
    v = r * (c * v - s * old);
  }
};
struct Course {
  std::array<Mode, 3> strings;
  double coupling;
  double damper_weight;
  // One weakly radiating transverse mode for the course. A slow rotation
  // against the in-phase vertical velocity shares energy without creating it.
  Mode transverse;
  double mix, correction, pickup;
};
struct Key {
  std::vector<Course> modes;
  int wires;
  double mass, stiffness, release, damp = 1, speed = 0, dent = 0, reaction = 0;
  double clearance, return_rate, lift_rate;
  int off = 0, contact = 0;
  Key(int midi, bool alone, double spread, double hardness, double character) {
    const double f = 440 * std::exp2((midi - 69) / 12.);
    const double reg = std::log2(f / 220);
    wires = alone ? 1 : midi < 34 ? 1 : midi < 47 ? 2 : 3;
    const double impedance = std::clamp(2.32 * std::pow(220 / f, .64), .69, 9.);
    const double norm = std::sqrt(4 * f / impedance);
    // Above E5 taper the effective hammer mass. On these short wires
    // the longer force pulse was favoring the octave on soft strikes.
    const double u = std::clamp((midi - 76) / 12., 0., 1.);
    const double treble = u * u * (3 - 2 * u);
    mass = .0081 * std::exp2(-.30 * reg) * (1 - .36 * treble);
    // The same felt patch spans more of a shorter speaking length.
    const double footprint = .00023 + .006 * treble;
    stiffness = hardness * 400 * std::exp2(.98 * reg);
    // The top courses on the full keyboard ring without dampers.
    release = midi >= 90 ? 0 : std::clamp(19 + 4.5 * reg, 10., 37.);
    // Different damper heights and inertia make a shallow pedal change
    // clear the bass and skim the upper courses at different times.
    clearance = .86 + .028 * reg + .012 * character;
    return_rate = 1 - std::exp(-dt / (.016 - .002 * reg));
    lift_rate = 1 - std::exp(-dt / (.007 - .001 * reg));
    const double B = .000058 + .000010 * std::pow(220 / f, 1.38) +
                     .000082 * std::pow(f / 440, 1.62);
    const double strike = .115 + .006 * character - .008 * reg;
    const double pan = .5 - .063 * reg;
    const double beats =
        spread * (.119 + .021 * character) * std::pow(f / 440, .57);
    for (int n = 1; n <= 90; n++) {
      const double hz = f * n * std::sqrt((1 + B * n * n) / (1 + B));
      if (hz > 11500)
        break;
      const double loss = .065 + .144 * std::pow(f / 440, .84) + .000091 * hz +
                          .000000135 * hz * hz;
      const double hammer = norm * std::sin(.5 * tau * n * strike) *
                            std::exp(-footprint * n * n) / wires;
      const double sign = n % 2 ? 1 : -1;
      const double foot = sign * std::sqrt(impedance / wires);
      const double radiation =
          foot / std::sqrt(1 + B * n * n) * (.396 + 1.71 * hz / (hz + 950)) *
          std::pow(f / 220, .37) / (1 + std::pow(hz / 4100, 2.6));
      auto wire = [&](int j) {
        const double delta = wires == 1   ? 0
                             : wires == 2 ? j - .5
                             : j == 0     ? -.72
                             : j == 1     ? 0
                                          : 1.28;
        const double pitch =
            hz * (1 + beats * delta / f) * (1 + delta * .00000018 * n * n);
        return Mode(pitch, loss * (1 + .043 * delta),
                    hammer * (1 + .08 * delta),
                    foot * (.36 + .65 * hz / (hz + 480)), radiation,
                    pan - .057 * delta);
      };
      const double split = .050 + .00013 * hz + .013 * character;
      Mode side(hz + split, .63 * loss, 0, 0, 0, pan);
      const double angle = dt * (.48 + .00049 * hz);
      modes.push_back({{wire(0), wire(1), wire(2)},
                       (.21 + .00042 * hz) * dt / wires,
                       .72 + .83 * hz / (hz + 550),
                       side,
                       std::sin(angle) / std::sqrt(wires),
                       (std::cos(angle) - 1) / wires,
                       .42 * radiation * std::sqrt(wires)});
    }
  }
  void strike(double velocity, int until) {
    // Only the hammer starts afresh. Even a dry repeat inherits the moving
    // wire.
    speed = .19 + 4.28 * std::pow(velocity, 1.43);
    dent = 0;
    contact = 0;
    off = until;
  }
  void impact() {
    reaction = 0;
    constexpr double h = dt / 6;
    for (int j = 0; j < 6; j++) {
      double surface = 0;
      for (auto &course : modes)
        for (int j = 0; j < wires; j++) {
          auto &m = course.strings[j];
          surface += m.felt * m.v;
        }
      // Hardening felt with a loading/unloading loop, unilateral contact.
      const double relative = speed - surface;
      dent += h * relative;
      const double impulse = h * stiffness *
                             std::pow(std::max(0., dent) * 1000, 2.62) *
                             std::clamp(1 + .12 * relative, .35, 1.65);
      reaction += impulse;
      speed -= impulse / mass;
      for (auto &course : modes)
        for (int j = 0; j < wires; j++) {
          auto &m = course.strings[j];
          m.v += impulse * m.felt;
          double old = m.x;
          m.x = m.hs * m.v + m.hc * old;
          m.v = m.hc * m.v - m.hs * old;
        }
    }
    if ((dent < -.00010 && speed < 0) || ++contact > rate * .012) {
      contact = -1;
      speed = 0;
    }
  }
};
} // namespace

// Arrays are constructed and bounded by the Python score adapters. All study keys, including
// unstruck ones, participate in the same bridge from the first sample.
extern "C" void play(int frames, int count, const int *midi,
                     const double *variation, int events, const int *strikes,
                     const double *velocity, const double *pedal,
                     const double *setup, double *out, double *residual,
                     double *knocks) {
  std::vector<Key> keys;
  for (int j = 0; j < count; j++) {
    keys.emplace_back(midi[j], setup[0] == midi[j], setup[1], setup[2],
                      variation[j]);
    keys.back().contact = -1;
  }
  // Board modes are short lived. Seconds of sustain must come from the strings.
  std::vector<Mode> wood;
  for (double hz : {56.,   82.,   107.,  136.,  174.,  206.,  245., 289.,
                    331.,  384.,  447.,  530.,  627.,  716.,  844., 983.,
                    1154., 1408., 1731., 2095., 2590., 3170., 4020.}) {
    const double area = 1 / std::sqrt(1 + hz / 1050);
    wood.emplace_back(hz, 9 + hz * .034, 0, -6 * area, 12 * area,
                      .5 + .24 * std::sin(hz));
  }
  int next = 0;
  const double joint = setup[3] * dt;
  for (int i = 0; i < frames; i++) {
    while (next < events && strikes[3 * next] == i) {
      keys[strikes[3 * next + 1]].strike(velocity[next], strikes[3 * next + 2]);
      ++next;
    }
    double flux = 0, left = 0, right = 0;
    for (auto &key : keys) {
      const double closed = std::max(0., 1 - pedal[i] / key.clearance);
      const double target = i < key.off ? 0 : closed;
      const double rate = target < key.damp ? key.lift_rate : key.return_rate;
      // The key has lifted the damper by hammer contact. A change of pedal
      // alone has inertia in both directions. Light contact darkens the tail.
      key.damp = i < key.off ? 0 : key.damp + rate * (target - key.damp);
      const double pressure = key.damp * key.damp;
      const double friction =
          dt * key.release * pressure * (.29 + .71 * key.damp);
      const bool striking = key.contact >= 0;
      if (striking) {
        key.impact();
        knocks[i] += key.reaction;
      }
      for (auto &course : key.modes) {
        const double r = 1 - friction * course.damper_weight;
        double common = 0;
        for (int j = 0; j < key.wires; j++) {
          auto &m = course.strings[j];
          if (striking) {
            m.v *= m.gain * r;
            m.x *= m.gain * r;
          } else
            m.step(r);
          common += m.v;
          double signal = (.88 * m.x + .28 * m.v) * m.pickup;
          left += signal * m.left;
          right += signal * (1 - m.left);
        }
        auto &side = course.transverse;
        side.step(r);
        const double change = course.correction * common - course.mix * side.v;
        side.v += course.mix * common + course.correction * key.wires * side.v;
        const double signal = (-.40 * side.x - .90 * side.v) * course.pickup;
        left += signal * side.left;
        right += signal * (1 - side.left);
        // Fast loss of in-phase motion leaves a slowly beating residue.
        for (int j = 0; j < key.wires; j++) {
          auto &m = course.strings[j];
          m.v += change - course.coupling * common;
          flux += m.bridge * m.v;
        }
      }
    }
    for (auto &m : wood) {
      m.step(1);
      flux += m.bridge * m.v;
      left += m.pickup * m.x * m.left;
      right += m.pickup * m.x * (1 - m.left);
    }
    // One reciprocal, dissipative bridge port. Open strings can take
    // energy from the board, so a damper lift really changes the instrument.
    const double transfer = flux * joint;
    for (auto &key : keys)
      for (auto &course : key.modes)
        for (int j = 0; j < key.wires; j++) {
          auto &m = course.strings[j];
          m.v -= m.bridge * transfer;
        }
    for (auto &m : wood)
      m.v -= m.bridge * transfer;
    out[2 * i] = left;
    out[2 * i + 1] = right;
  }
  for (int j = 0; j < count; j++)
    for (auto &course : keys[j].modes) {
      auto &side = course.transverse;
      residual[j] += side.x * side.x + side.v * side.v;
      for (int k = 0; k < keys[j].wires; k++) {
        auto &m = course.strings[k];
        residual[j] += m.x * m.x + m.v * m.v;
      }
    }
}
