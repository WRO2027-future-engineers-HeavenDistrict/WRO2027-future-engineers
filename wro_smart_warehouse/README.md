# wro_smart_warehouse

Gazebo simulation of the **WRO 2027 Future Engineers (Advanced)** smart warehouse field.
It contains the field only; there is no robot yet.

Built for ROS 2 Jazzy and Gazebo Harmonic.

Technical reference. Installation, launch arguments and troubleshooting are in the
[Turkish guide](../docs/SIMULASYON.md); a quick start in English is in the [main README](../README.md).

## Generate a world only

To write a world without starting Gazebo:

```bash
ros2 run wro_smart_warehouse generate_world --mission 2 --seed 7 --out ~/wro_ws/verification/my_world
```

## How it works

The launch file sets `GZ_SIM_RESOURCE_PATH` itself and bridges `/clock` to ROS.

There is no hand-written world file. `config/field.yaml` holds every dimension, and the
world is generated from it at every launch.

| File | Job |
|---|---|
| `config/field.yaml` | all dimensions, colours and masses |
| `wro_smart_warehouse/layout.py` | random layout for a mission and seed |
| `wro_smart_warehouse/world.py` | config + layout -> SDF world |
| `wro_smart_warehouse/meshes.py` | cone and pyramid shapes |
| `launch/field.launch.py` | generate the world, start Gazebo |
| `scripts/verify_sim` | run a world, measure it, take pictures |
| `test/test_field.py` | dimensions, mat alignment, layout rules |

**Frame:** origin at the field centre, floor at z = 0, +Y towards the workbench, +X to the
right when facing the workbench.

**Bays:** 1-3 left row, 4-6 middle, 7-9 right. The lowest number in a row is nearest the workbench.

**Box feet** (measured from figure 7 of the rules, about +-1 mm): two 12.6 mm wide runners along the
100 mm side, at the outer edges. Between them a gap 54.8 mm wide and 12 mm high runs under the whole
box, open at both 80 mm faces. Each runner also has two side windows, 31.25 mm long and 9.7 mm high.
All openings are open in the collision model too. On the racks an 80 mm face looks at each corridor;
on the workbench one looks at the field.

## Random layouts

- Both missions: corridors {1, 3} or {2, 4} are blocked by two cones each; the start station is left or right.
- Mission 1: an empty box in all nine bays; five different cards (1-9) on order areas 1-5; area 6 stays empty.
- Mission 2: four boxes on the workbench, each with one product. The four products are drawn from
  two cylinders, two pyramids and two blocks. Each rack row also has one empty box in a random bay. No cards.

### answer_key.json

Every generated world comes with `answer_key.json`, which lists what was placed where. It is
**only for scoring and tests**. The robot software must not read it, nor `world.sdf`, nor
Gazebo's pose topics: on the real field it only has its sensors.

## Test

```bash
colcon test --packages-select wro_smart_warehouse && colcon test-result --verbose
ros2 run wro_smart_warehouse verify_sim --mission 1 --out ~/wro_ws/verification/mission1
```

`verify_sim` runs Gazebo without a window, fails if a box, cone or product moves by more than
2 mm or tilts by more than 1 degree, and saves camera pictures and `report.json`.
Add `--no-cameras` to measure speed without rendering.

## Assumptions to check on the real field

Values in `field.yaml` are marked K (written in the rules), M (measured from the mat drawing,
may be a few mm off) or V (our assumption). The assumptions are:

- Wall thickness 20 mm.
- Rack legs and floor bars have a 15 x 15 mm section; the red front and back edges are 5 mm deep strips on the shelves.
- Workbench top and legs are 15 mm thick.
- Box walls are 3 mm.
- Cone: 5 mm base plate, 65 mm bottom and 14 mm top diameter.
- Cards are 0.5 mm thick with 16 mm dots, and have no collision shape.
- Friction is 0.6 everywhere. It has not been measured.

Physics runs in 2 ms steps. With 1 ms steps mission 2 ran slower than real time on an RTX 2060 laptop.

## License

MIT, except `media/warehouse_mat.png`: the mat artwork belongs to WRO and is not covered.
