import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, Easing, Img, Sequence, continueRender, delayRender, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from 'remotion';

type Scene =
  | {type: 'hook'; text: string}
  | {type: 'points'; title?: string; items: string[]}
  | {type: 'stat'; value: number; suffix?: string; prefix?: string; label: string}
  | {type: 'cta'; text: string; sub?: string};

export type PromoProps = {
  format: '9:16' | '16:9' | '1:1' | '4:5';
  fps: number;
  brand: {name: string; colors: {bg: string; ink: string; accent: string; alt: string}; font: string;
    fontFile?: string | null; logo?: string | null};
  scenes: Scene[];
};

// Craft timing: hold = 0.5 s + 0.3 s per word read; last scene at least 2.5 s; flood transition 0.4 s.
const words = (s: Scene): number => {
  if (s.type === 'hook') return s.text.split(/\s+/).length;
  if (s.type === 'points') return (s.title ?? '').split(/\s+/).length + s.items.join(' ').split(/\s+/).length;
  if (s.type === 'stat') return 1 + s.label.split(/\s+/).length;
  return s.text.split(/\s+/).length + (s.sub ? 1 : 0);
};
const ENTER = 0.7;
export const sceneFrames = (s: Scene, fps: number, last: boolean) =>
  Math.round(fps * Math.max(last ? 2.8 : 1.6, ENTER + 0.5 + 0.3 * words(s)));
export const promoDuration = (p: PromoProps) =>
  p.scenes.reduce((a, s, i) => a + sceneFrames(s, p.fps, i === p.scenes.length - 1), 0);

const arrive = Easing.out(Easing.exp); // arrivals land on a long tail
const both = Easing.inOut(Easing.quad); // floods / camera moves

// Per-word blur-in: 6px -> 0 over ~0.13 s, words 0.067 s apart, no slide. Landed titles stay still.
const BlurWords: React.FC<{text: string; start?: number; color: string; size: number; weight?: number;
  accentWord?: number; accent?: string}> = ({text, start = 0, color, size, weight = 800, accentWord, accent}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ws = text.split(/\s+/);
  return (
    <div style={{fontSize: size, fontWeight: weight, lineHeight: 1.04, letterSpacing: '-0.02em', color,
      display: 'flex', flexWrap: 'wrap', gap: `0 ${size * 0.26}px`}}>
      {ws.map((w, i) => {
        const t0 = start + i * 0.067 * fps;
        const p = interpolate(f, [t0, t0 + 0.13 * fps], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: arrive});
        return (
          <span key={i} style={{opacity: p, filter: `blur(${(1 - p) * 6}px)`, color: i === accentWord ? accent : color}}>{w}</span>
        );
      })}
    </div>
  );
};

const Flood: React.FC<{color: string; dur: number}> = ({color, dur}) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: both});
  // wipe in then out from the bottom edge: covers the cut so the change has a cause
  const top = p < 0.5 ? 100 - p * 200 : 0;
  const bottom = p < 0.5 ? 0 : (p - 0.5) * 200;
  return <AbsoluteFill style={{background: color, clipPath: `inset(${top}% 0 ${bottom}% 0)`}} />;
};

const SceneView: React.FC<{s: Scene; p: PromoProps; len: number}> = ({s, p, len}) => {
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const c = p.brand.colors;
  const unit = Math.min(width, height);
  const portrait = height > width;
  const pad = unit * 0.09;
  // exits 40-50% shorter than entrances: quick fade in the last 0.25 s
  const exit = interpolate(f, [len - 0.25 * fps, len], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic)});
  // content block is vertically centred (slightly above centre, clear of 9:16 platform UI in the bottom fifth)
  const box: React.CSSProperties = {position: 'absolute', left: pad, right: pad, top: 0, bottom: portrait ? height * 0.12 : 0,
    display: 'flex', flexDirection: 'column', justifyContent: 'center', opacity: exit};
  if (s.type === 'hook') {
    const ws = s.text.split(/\s+/);
    return (
      <AbsoluteFill style={{background: c.bg}}>
        <div style={box}><BlurWords text={s.text} color={c.ink} size={unit * (portrait ? 0.16 : 0.11)} accentWord={ws.length - 1} accent={c.accent} /></div>
      </AbsoluteFill>
    );
  }
  if (s.type === 'points') {
    return (
      <AbsoluteFill style={{background: c.alt}}>
        <div style={box}>
          {s.title && <BlurWords text={s.title} color={c.bg} size={unit * (portrait ? 0.07 : 0.06)} weight={600} />}
          <div style={{marginTop: unit * 0.06}}>
            {s.items.map((it, i) => {
              const t0 = (0.35 + i * 0.35) * fps;
              const sp = spring({frame: f - t0, fps, config: {damping: 200}, durationInFrames: Math.round(0.5 * fps)});
              return (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: unit * 0.035, marginBottom: unit * 0.035,
                  opacity: sp, translate: `${(1 - sp) * unit * 0.04}px 0px`}}>
                  <div style={{width: unit * 0.035, height: unit * 0.035, borderRadius: '50%', background: c.accent, flex: 'none'}} />
                  <div style={{fontSize: unit * (portrait ? 0.11 : 0.085), fontWeight: 800, color: c.bg, letterSpacing: '-0.02em'}}>{it}</div>
                </div>
              );
            })}
          </div>
        </div>
      </AbsoluteFill>
    );
  }
  if (s.type === 'stat') {
    const n = interpolate(f, [0.15 * fps, 1.1 * fps], [0, s.value], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: arrive});
    return (
      <AbsoluteFill style={{background: c.bg}}>
        <div style={box}>
          <div style={{fontSize: Math.min(unit * (portrait ? 0.5 : 0.42), (width * (portrait ? 0.72 : 0.6)) / (0.62 * `${s.prefix ?? ''}${s.value}${s.suffix ?? ''}`.length)), fontWeight: 900, color: c.accent, lineHeight: 0.9, letterSpacing: '-0.05em',
            fontVariantNumeric: 'tabular-nums'}}>{s.prefix ?? ''}{Math.round(n)}{s.suffix ?? ''}</div>
          <div style={{marginTop: unit * 0.04}}><BlurWords text={s.label} start={0.6 * fps} color={c.ink} size={unit * (portrait ? 0.09 : 0.075)} weight={700} /></div>
        </div>
      </AbsoluteFill>
    );
  }
  const sc = spring({frame: f, fps, config: {damping: 14, stiffness: 120, mass: 0.8}});
  return (
    <AbsoluteFill style={{background: c.accent, justifyContent: 'center', alignItems: 'center'}}>
      <div style={{textAlign: 'center', padding: pad, scale: String(0.85 + 0.15 * sc)}}>
        {p.brand.logo && <Img src={staticFile(p.brand.logo)} style={{height: unit * 0.14, marginBottom: unit * 0.05}} />}
        <div style={{fontSize: unit * 0.13, fontWeight: 900, color: c.bg, letterSpacing: '-0.03em', lineHeight: 1}}>{s.text}</div>
        {s.sub && <div style={{marginTop: unit * 0.05, fontSize: unit * 0.055, fontWeight: 600, color: c.ink,
          opacity: interpolate(f, [0.4 * fps, 0.7 * fps], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>{s.sub}</div>}
      </div>
    </AbsoluteFill>
  );
};

export const Promo: React.FC<PromoProps> = (p) => {
  const {fps} = useVideoConfig();
  const [handle] = useState(() => (p.brand.fontFile ? delayRender('font') : null));
  useEffect(() => {
    if (!p.brand.fontFile || handle === null) return;
    const ff = new FontFace(p.brand.font, `url(${staticFile(p.brand.fontFile)})`);
    ff.load().then((x) => { document.fonts.add(x); continueRender(handle); });
  }, [handle, p.brand.font, p.brand.fontFile]);
  let at = 0;
  const flood = Math.round(0.4 * fps);
  return (
    <AbsoluteFill style={{fontFamily: `'${p.brand.font}', Inter, system-ui, sans-serif`, background: p.brand.colors.bg}}>
      {p.scenes.map((s, i) => {
        const len = sceneFrames(s, fps, i === p.scenes.length - 1);
        const from = at;
        at += len;
        return (
          <React.Fragment key={i}>
            <Sequence from={from} durationInFrames={len}><SceneView s={s} p={p} len={len} /></Sequence>
            {i > 0 && <Sequence from={from - Math.round(flood / 2)} durationInFrames={flood}>
              <Flood color={i % 2 ? p.brand.colors.accent : p.brand.colors.ink} dur={flood} /></Sequence>}
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};
