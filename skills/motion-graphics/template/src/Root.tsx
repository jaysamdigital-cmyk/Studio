import {Composition} from 'remotion';
import {Promo, promoDuration, PromoProps} from './Promo';
import data from './promo.json';

const SIZES: Record<string, [number, number]> = {
  '9:16': [1080, 1920], '16:9': [1920, 1080], '1:1': [1080, 1080], '4:5': [1080, 1350],
};

export const Root: React.FC = () => {
  const props = data as unknown as PromoProps;
  return (
    <Composition
      id="Promo"
      component={Promo}
      defaultProps={props}
      fps={props.fps}
      width={SIZES[props.format][0]}
      height={SIZES[props.format][1]}
      durationInFrames={promoDuration(props)}
      // --props='{"format":"16:9",...}' overrides everything, so one template serves every placement
      calculateMetadata={({props: p}) => ({
        durationInFrames: promoDuration(p as PromoProps),
        fps: (p as PromoProps).fps,
        width: SIZES[(p as PromoProps).format][0],
        height: SIZES[(p as PromoProps).format][1],
      })}
    />
  );
};
