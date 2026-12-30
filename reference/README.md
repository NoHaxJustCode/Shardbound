# Reference only

Parts of the retired Godot prototype that the Unreal rebuild has not replaced yet. **Nothing here is built, tested or
imported, and nothing here may be extended** (D046). Delete a folder once Unreal has its own version.

| Folder | What it is for |
| --- | --- |
| `godot-rules/` | The C# combat, item, story and save rules, with their tests. The checklist for [docs/unreal/README.md](../docs/unreal/README.md) |
| `godot-ui/` | The approved glass interface (D041): its shader and layout code |

The whole Godot project is at commit `de1ab19`. To look at it: `git checkout de1ab19 -- game src tests` (do not commit the result).
