# AisleProof
### Innodata AI Hackathon · Track 2 · Visual Task Factory

A warehouse planning assistant can pick the dock that looks closest and still direct a cart into a dead end. AisleProof tests whether a vision model can follow the aisles, account for passage width and revise its answer when a single square changes.

**Start the demo.** Open `Demo.html` in a browser. Choose a plan, enter your answer, and switch between Original, Route change and Control edit. The orange outline locates the edited square. After scoring, choose a dock to trace its shortest route. **Generate a new plan** constructs a fresh cart-reachability triplet in the browser and verifies it from its rendered pixels. The CLI generates reproducible releases in all four question families.

**Read the findings.** `Technical_Brief.pdf` illustrates one actual intervention. `evidence/` contains the complete control predictions, raw visual-pilot responses, answer keys, scores, a replay check and test output. [Watch the 56-second narrated walkthrough on YouTube](https://www.youtube.com/watch?v=qrx1nBAdIEA).

## Reproduce the release

Use Python 3.12 and the pinned Pillow release. The generator, verifier and demonstration run without an API account. From the extracted AisleProof folder run the following commands in a cloud shell or development environment.

```bash
python -m pip install -r requirements.txt
python restore_images.py
python -m unittest discover -s tests -v
python -m aisleproof verify sample
python -m aisleproof generate replay --seed 20261202 --groups 48
python -m aisleproof baselines replay replay-results
python -m aisleproof demo replay replay-demo.html
python -m aisleproof score evidence/pilot evidence/pilot/responses.json
```

The standalone demo embeds all 144 lossless PNGs. The restore command expands them into the sample image folder and checks every image against the release hash. The downloadable ZIP already includes these files.

Use a fresh output folder for each generation. A group contains three images. For a new 36-task release use `python -m aisleproof generate another --seed 31415 --groups 12`. Seed, group count, code and font/rasterizer versions determine reproducibility. The evidence replay ran on the same cloud runtime.

## Pipeline

1. **Generate.** A seeded maze carver builds a connected backbone, opens selected cross aisles, introduces narrow passages, and places S and two docks. Added restrictions can disconnect destinations. Movement is four-directional and every move costs one.
2. **Find a controlled edit.** Sample one-cell changes until the answer flips. Choose a second edit starting from the same original that preserves its answer. Some distance groups require a finite detour on both plans. Variant wording is identical and public task order is shuffled.
3. **Prove the answer.** Breadth-first search solves the symbolic board. A separately implemented reader samples five interior points in each PNG tile, recovers marker positions and terrain from the published colors, parses the visible question and repeatedly relaxes distances. A mismatch stops the release. The release audit also checks image hashes, matched prompts, pair labels and the changed pixel-decoded square.
4. **Evaluate.** Send only image bytes, movement rules and the question. IDs, filenames, keys and oracle metadata never enter a model prompt. The CLI preserves raw response text and reported model IDs. The demo embeds answers for teaching. Use the model adapter for blinded evaluation.
5. **Score.** Whitespace and case are normalized, then the whole answer token must match. Missing and empty predictions count as incorrect. An unknown or duplicate ID is rejected. Pair success requires both answers to be right. Triplet success requires all three.

## Released data and observations

The release contains 144 distinct PNGs across 48 groups, 36 tasks per reasoning family, 72 foot tasks and 72 cart tasks. Boards are split evenly between 7 × 7 and 9 × 9. All 144 image-derived answers agree with the graph answers. All 48 causal edits change the answer and all 48 control edits preserve it.

| Evaluation | Correct images | Original + route change | Original + control | All three |
|---|---:|---:|---:|---:|
| Fixed response per question type | 47/144 | 0/48 | 17/48 | 0/48 |
| Manhattan distance, ignores blocked aisles | 56/144 | 0/48 | 20/48 | 0/48 |

The Manhattan shortcut uses the actual S, A and B locations. Keeping the terminals fixed across each group exposes the shortcut even where individual guesses look plausible. Reference agreement measures release integrity. The independently authored pixel verifier and graph solver still share the same published map specification.

### Multimodal pilot

Codex (GPT-6-based multimodal assistant) answered **15 of 16** tasks on a separate generator seed. It answered 4/4 reachability, 4/4 distance, 4/4 nearest-dock and 3/4 coverage questions. On task `cbd3007961a4f602` it said two docks were reachable. Both independent solvers found zero. See the image and distances in `evidence/pilot/`.

The pilot used seed 906391 with 16 groups. We selected the first shuffled task for each previously unseen group, presented the resulting 16 prompts and maps on four numbered contact sheets, and recorded one response per task before inspecting its key. The evaluating assistant also helped implement this project and knew the rules and generation strategy. No generated image, reference answer or pilot response was manually repaired. This is a small, author-run session pilot, with no independent API replication or multiple-model ranking. Single-task-per-group sampling means no pilot pair score is defined. The packaged control results and the pilot use different data.

### Running other multimodal models

Configure the appropriate provider key in the cloud environment's secret settings. Supply a vision-capable model ID available to that account. The cloud build tested request formatting, extraction, limit and resume behavior with mocked responses. No paid provider API calls were made for the submitted results.

```bash
python -m aisleproof ask sample openai-run.jsonl --provider openai --model YOUR_OPENAI_MODEL --limit 6
python -m aisleproof ask sample gemini-run.jsonl --provider gemini --model YOUR_GEMINI_MODEL --limit 6
python -m aisleproof score sample openai-run.jsonl
```

The adapter reads `OPENAI_API_KEY` or `GEMINI_API_KEY` only from the environment. Each invocation makes at most the specified number of new task requests, with up to two retries per request for transient HTTP errors. Reuse the same output file sequentially to resume. For a complete comparison, finish all 144 tasks with each model and retain raw outputs. Everyone receives the same task order. Partial runs retain the full release denominator.

## Inspect the package

| Path | Contents |
|---|---|
| `aisleproof/layout.py`, `render.py` | Seeded generator, interventions, graph oracle and PNG renderer |
| `aisleproof/verify.py`, `dataset.py` | Independent image reader, distance solver and release audit |
| `aisleproof/providers.py`, `score.py` | Provider adapters, strict grader and shortcut controls |
| `aisleproof/demo.py`, `demo-template.html` | Standalone exhibit exporter and in-browser live generator |
| `sample/tasks.json`, `sample/images/` | Model-visible questions, rules and PNGs |
| `sample/key.json`, `release.json`, `audit.json` (inside sample) | Judge-only keys, group metadata, release seed, hashes and audit |
| `evidence/pilot/`, `evidence/*-predictions.json` | Scorable raw responses and held-out pilot images |
| `tests/` | Known-answer, corruption, reproducibility, adapter and scoring checks |

**Scope.** Fixed-format lossless floor-plan symbols make independent decoding practical. The current release covers one floor, two docks and two movement profiles. Photographed maps, diagonal travel, cart turning radius and changing traffic would require additional rules and validation. This prototype measures reading of synthetic plans.

**Implementation and attribution.** Built with AI assistance in Codex Cloud. Python standard library handles generation, search, IO, HTTP and testing. Pillow renders PNGs and supplies its default font. The browser demo uses HTML, CSS, JavaScript and Canvas. All layouts and recorded predictions were produced for this entry. Provider interfaces follow the [OpenAI vision guide](https://developers.openai.com/api/docs/guides/images-vision) and [Gemini generateContent reference](https://ai.google.dev/api/generate-content).

### Docker entry point

Run these commands from the AisleProof folder in a Docker-capable environment. The judge can also use the Python commands above. The evidence in this entry was collected directly in the Codex Cloud Python runtime. The cloud builder did not supply a Docker daemon.

```bash
docker build -t aisleproof .
docker run --rm aisleproof
docker run --rm aisleproof python -m unittest discover -s tests -v
```

The organizer-format presentation is included as `AisleProof_Solution_Deck.pdf`.
