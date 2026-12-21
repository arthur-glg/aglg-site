---
titre: "Bohinj"
zone: "hand"
sous-titre: "Sorcery — Reconstruction"
tag: ["data fusion", "gaussian processes", "limnology"]
flavor-text: "Piece the lake back together."
image: "bohinj.png"
pipcolor: "#46A3EC"
type: "text"
---

## Rebuilding the lake from imperfect data

*Work in progress.*

## The subject

Understanding aquatic ecosystems means knowing how water quality varies in space and in time. But the data we have is never complete: grab samples are sparse, satellite images are blocked by clouds, high-frequency sensors drift, and vertical profiles only tell us about a single point.

The goal is to **reconstruct a full water-quality field C(x, y, t) from these degraded and heterogeneous observations, with a quantified uncertainty**, and without relying on a physical model at this stage.

## The approach

Before touching real data, I test the methods on a controlled playground, an **OSSE** (Observing System Simulation Experiment). The idea is simple: simulate a lake where the truth is known, observe it the way real instruments would, then check how well each method recovers the original field.

- **Three reference simulations**: Fisher-KPP spreading, nutrient-limited growth, and advection by a gyre.
- **Observation operators**: grab sampling, cloudy satellite imagery, and drifting sensors.
- **Reconstruction methods**: inverse distance weighting (IDW) as a baseline, then Gaussian processes with RBF, Matérn and periodic kernels.

Everything is written in Julia.

## Where it stands

The reconstruction phase has just begun. Results will come once the Gaussian-process methods have been confronted with the simulated observations.
