// Makes the test frames before the browser checks, so the frame player has frames to play.
import { makeTestFrames } from '../scripts/test-frames.mjs';

export default async function globalSetup() {
  await makeTestFrames();
}
