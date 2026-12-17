// Read task records as JSON Lines and emit one response per line.
import { getLlama, LlamaCompletion } from "node-llama-cpp";
import { createInterface } from "node:readline";
import { performance } from "node:perf_hooks";

const engine = await getLlama({ gpu: false, build: "never" });
const model = await engine.loadModel({ modelPath: process.argv[2] });
const context = await model.createContext({ contextSize: 4096, threads: 4 });
const sequence = context.getSequence();
const completion = new LlamaCompletion({ contextSequence: sequence });
for await (const line of createInterface({ input: process.stdin })) {
  const { id, format, prompt } = JSON.parse(line);
  await sequence.clearHistory();
  const input = model.tokenize(
    "<|im_start|>user\n" + prompt + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n", true
  );
  let output = 0;
  const start = performance.now();
  const answer = await completion.generateCompletion(input, {
    temperature: 0, seed: 42, maxTokens: 768,
    onToken: tokens => { output += tokens.length; }
  });
  console.log(JSON.stringify({ id, format, answer, input: input.length, output,
    seconds: Number(((performance.now() - start) / 1000).toFixed(3)) }));
}
await engine.dispose();
