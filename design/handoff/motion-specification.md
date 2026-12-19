# Motion specification

All timings are provisional from the brief, not observed in references. Cubic easing: (0.22, 1, 0.36, 1). Motion must not delay acknowledgement or interfere with inference.

| Sequence | Target specification | Local status |
|---|---|---|
| Splash mark → avatar | 480 ms scale and shape interpolation | Static endpoints; morph pending |
| Home entrance | 320 ms opacity/8 dp translation, 40 ms stagger | Content entrance implemented; stagger pending |
| Idle | 4000 ms ±5 dp breathing; sparse blink | Breathing implemented; blink pending |
| Voice activation | 480 ms hero expansion | State switch only |
| Listening | 700 ms scripted waveform cycles | Implemented simulation |
| Waveform → processing | 480 ms matched layers | Pending |
| Processing → speaking | 480 ms facial transition | Static states only |
| Navigation selection | 220 ms active indicator shift | Static highlight only |
| Task completion | 220 ms check, 300 ms collapse | Scripted result route |
| Calendar selection | 220 ms selection movement | Click selection; no movement tween |
| Review sheet | 360 ms controlled spring | Full review screen; overlay pending |
| Execution | Per-step 300 ms status changes | Scripted states; sequence automation pending |
| Success | 700 ms restrained bounce | Static success + breathing |
| Error | 220 ms gentle attention | Static recovery state |
| Theme | 300 ms coordinated colors | Instant change |

Reduced motion removes continuous movement, transforms and transitions. Text and badges retain state information. CSS respects OS prefers-reduced-motion and the demo checkbox. Figma reactions use short dissolve; reduced-motion prototype variants still require implementation. SVGs are editable keyframes, not genuine runtime animation exports.
