# ENGINE-014 inherited regression mapping — source plan
Yard06 baseline b9c9ae400b0029499c223314cc0135ed5abfbcb3, CI 47494223455 (144/144). Preserve the build. This file defines execution, not acceptance. Current Yard07 has separate targeted source tests; their success is not a replacement for inherited coverage.

| Prior acceptance family | Yard07 execution | Status |
| --- | --- | --- |
| 26 condition model | test_yard06_condition.gd on pinned Godot 4.5.1 | Retained; rerun each revision |
| 23 normal gameplay/main checks | test_godot013_internal.py with Yard07 scene as project main | Required full source run |
| 36 expanded ordinary-input checks | test_godot013_regression.py on same Yard07 scene | Required full source run |
| 23 standalone main | same test on exact embedded-PCK Linux export with project argument "-" | Pending |
| 36 standalone expanded | same test on exact embedded-PCK Linux export | Pending |

The exact legacy checker remains authoritative for all 59 check names. Do not silently relax conditions or reuse Yard06 result files. Investigate any failures and explicitly map equivalent evidence where an intentional contract or control change invalidates a legacy assertion. Record exact source SHA and run ID. The new Yard07 suite and support adapter tests are additive. Native Windows launch, audio listening and soak are separate independent QA gates.

Full source workflow: dispatch ENGINE-014 foundation with full_regression=true, inspect encrypted evidence in yard07 and legacy subdirectories. No export until additional damaged-handling/optional severity/weapon gates and legacy source regression are resolved. Windows build must use exact source and pinned export templates, embedded PCK PE32+ verification and private encrypted transfer; replay both legacy and new suites on standalone Linux export before packaging. No creative approval claimed.
