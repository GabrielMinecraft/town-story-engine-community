# Sound effect sources

- `step_*`, `hit_*`, `punch*`, `metal*`, `wood_knock`, `plate`, `cloth`, `door_*`, `ui_*`: Kenney "Impact Sounds", "RPG Audio", "Interface Sounds" (kenney.nl), CC0 1.0 public domain.
- `bodyfall_*`, `whoosh_*`, `bird_*`, `fire_alarm`, `bus_pass`, `honk` ("Bus horns", #3593), `flies` ("Many flies", #0822), `amb_*`: BigSoundBank.com (Joseph Sardin), royalty-free, free for commercial use. Do not resell the raw sounds.
- `clock_bong_*` (#3360 "1 pendulum chime"; `_1` is pitched 3 semitones down), `clock_tick_*` (#1567 "Grandfather clock, ticking"), `creak_*` (#3211, #3205, #3207 "Creaking Door"), `glass_knock_*` (#0319, #0320 "Knock on a Glass Door"), `buzz_*` (#2143, #2146 "Flashing light bulb", #2118 "Neon or transformer"), `beep_*` (#1417, #3527 "Beep of a Cash Register"): BigSoundBank.com (Joseph Sardin), CC0. Added 2026-12-17.
- `party_horn_*` (#1553, #1555, #1557 "Party horn" #1 / #3 / #5), `phone_buzz` (#1035 "Mobile Vibrator in a Hand", the loudest 1.6 s), `crowd_far_*` (#0236, #0237 "Shouts and Applauses of Teens", low-passed): BigSoundBank.com (Joseph Sardin), CC0. Added 2026-12-22 (`build_sfx_lib.py --party <dir>`).
- `ice_freeze_*`, `ice_shatter_*`: synthesized from scratch (no recorded samples) by `tools/make_clock_sfx.py` in pearbearr's fork, free to use like CC0. Added 2026-12-25 (fork review round 2) for the ice freeze / thaw.

Rebuild with `python bounce/tools/build_sfx_lib.py <kenney_extract_dir> <bigsoundbank_mp3_dir>`. The clock / house set
had its own one-off builder (`bounce/tools/build_sfx_clock.py`, removed); the source ids are listed above, and the
script is still in history at commit 2852e5c if it is ever needed again.
