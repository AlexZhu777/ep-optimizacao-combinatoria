# Cylinder Selection Optimization

This project implements an optimization solution using Google OR-Tools to select cylinders from a dataset while satisfying specific constraints on containers, weight, and volume.

## Problem Description

The optimization problem aims to:
- Select exactly 35 containers
- Achieve a total weight of 18,844g
- Achieve a total volume of 5,163.69mL
- Maintain hierarchical relationships between cylinders, boxes, and containers

## Requirements

- Python 3.13 or later
- Required packages:
  - ortools==9.14.6206
  - pandas
  - numpy

## Setup

1. Create and activate a virtual environment:
```cmd
python -m venv .venv
.venv\Scripts\activate
```

2. Install the required packages:
```cmd
python -m pip install --upgrade pip setuptools wheel
python -m pip install ortools pandas
```

## Input Data

The program expects a CSV file named `dados.csv` with the following columns:
- Contêiner (Container)
- Caixa (Box)
- Cilindro (Cylinder)
- Peso do cilindro (g) [Cylinder Weight]
- Volume do cilindro (mL) [Cylinder Volume]

## Running the Program

1. Make sure your `dados.csv` is in the same directory as `main.py`
2. Run the program:
```cmd
python main.py
```

## Output

The program will:
1. Load and clean the data (removing entries with weight 999)
2. Formulate and solve the optimization model
3. Generate a solution showing:
   - Selected cylinders with their container/box information
   - Total containers selected
   - Total weight achieved
   - Total volume achieved
4. Save the results to `solucao.csv`

## Optimization Constraints

The model enforces several constraints:
1. Hierarchical relationships:
   - If a cylinder is selected, its box must be selected
   - If a box is selected, its container must be selected
   - If a container/box is selected, at least one of its children must be selected
2. Target constraints:
   - Exactly 35 containers
   - Total weight exactly 18,844g
   - Total volume exactly 5,163.69mL

## Solution Time

The solver is configured with a 30-second time limit. If a solution isn't found within this time:
- It may indicate the problem is too complex
- The constraints might be too restrictive
- There might not be a feasible solution

## Error Handling

The program includes error handling for:
- Missing input file
- Empty dataset after cleaning
- Infeasible solutions
- Solver timeout