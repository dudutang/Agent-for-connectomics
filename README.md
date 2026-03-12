# FlyWire Autonomous Proofreading Project

## Project Vision
This project aims to develop a systematic, autonomous approach to proofreading neuron reconstructions (specifically in the *Drosophila melanogaster* connectome) using the FlyWire dataset and Neuroglancer interface.

The ultimate goal is to train an agent capable of navigating the 3D visual landscape of EM datasets, identifying structural anomalies like false merges and false splits, and executing the necessary corrections.

## Directory Structure
- `/knowledge_base`: Contains compiled structural and anatomical guidelines critical for accurate neuron proofreading.
  - `neuroglancer_navigation.md`: Cheatsheet and programmatic approach to driving the Neuroglancer UI.
  - `error_identification.md`: Morphological hallmarks of false merges and false splits.
  - `drosophila_neuroanatomy.md`: Key biological constraints (e.g., unipolarity) used as invariants for error checking.
- `/scripts`: Utility scripts used during the training and validation process (e.g., image annotation tools).

## Current Phase: Knowledge Acquisition & Rules Engine
We have completed initial sandbox exploration, validating the ability to identify key features like cell bodies (somata) and recognizing violation of biological rules (multipolarty indicating false merges). The next steps involve translating these rules into programmatic checks.
