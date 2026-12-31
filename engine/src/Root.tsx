import React from "react";
import { Composition } from "remotion";
import { Ep01Scene1 } from "./scenes/Ep01Scene1";
import { Ep01Scene1V2 } from "./scenes/Ep01Scene1V2";
import timing from "./scenes/ep01_scene1_timing.json";
import { Ep02Caffeine } from "./Ep02Caffeine";
import ep02Script from "../../episodes/ep02-caffeine/script.json";
import { V3SmokeTest } from "./v3/V3SmokeTest";
import { Ep03StandUpDizzy } from "./v3/Ep03StandUpDizzy";
import { Ep04ToiletSyncope } from "./v3/Ep04ToiletSyncope";
import { Ep04PoophoriaAnime } from "./v3/Ep04PoophoriaAnime";
import { Ep05OwnFartSmellGood } from "./v3/Ep05OwnFartSmellGood";
import { V4KitSmokeTest } from "./v3/V4KitSmokeTest";
import { V42AnimeSmokeTest } from "./v3/V42AnimeSmokeTest";
import { V43AnimeSmokeTest } from "./v3/V43AnimeSmokeTest";
import { Ep06WasabiNose } from "./v3/Ep06WasabiNose";
import { Ep07LowHitStomach } from "./v3/Ep07LowHitStomach";

const FPS = 30;
const SCENE1_FRAMES = Math.ceil(timing.duration_sec * FPS);
const EP02_FRAMES = Math.round(ep02Script.duration * ep02Script.fps);

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Ep01Scene1"
        component={Ep01Scene1}
        durationInFrames={SCENE1_FRAMES}
        fps={FPS}
        width={1080}
        height={1920}
      />
      <Composition
        id="Ep01Scene1V2"
        component={Ep01Scene1V2}
        durationInFrames={SCENE1_FRAMES}
        fps={FPS}
        width={1080}
        height={1920}
      />
      <Composition
        id="Ep02Caffeine"
        component={Ep02Caffeine}
        durationInFrames={EP02_FRAMES}
        fps={ep02Script.fps}
        width={180}
        height={320}
        defaultProps={{ script: ep02Script }}
      />
      <Composition
        id="V3SmokeTest"
        component={V3SmokeTest}
        durationInFrames={144}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="V4KitSmokeTest"
        component={V4KitSmokeTest}
        durationInFrames={72}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="V42AnimeSmokeTest"
        component={V42AnimeSmokeTest}
        durationInFrames={96}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="V43AnimeSmokeTest"
        component={V43AnimeSmokeTest}
        durationInFrames={96}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="Ep03StandUpDizzy"
        component={Ep03StandUpDizzy}
        durationInFrames={516}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="Ep04ToiletSyncope"
        component={Ep04ToiletSyncope}
        durationInFrames={432}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="Ep04PoophoriaAnime"
        component={Ep04PoophoriaAnime}
        durationInFrames={360}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="Ep05OwnFartSmellGood"
        component={Ep05OwnFartSmellGood}
        durationInFrames={360}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="Ep06WasabiNose"
        component={Ep06WasabiNose}
        durationInFrames={528}
        fps={24}
        width={270}
        height={480}
      />
      <Composition
        id="Ep07LowHitStomach"
        component={Ep07LowHitStomach}
        durationInFrames={408}
        fps={24}
        width={270}
        height={480}
      />
    </>
  );
};
