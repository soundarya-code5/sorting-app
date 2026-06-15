from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import random

app = FastAPI(title="Sorting Visualizer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SortRequest(BaseModel):
    array: List[int]
    algorithm: str


class GenerateRequest(BaseModel):
    size: int = 10
    min_val: int = 1
    max_val: int = 100


COMPLEXITY = {
    "bubble": {"time": {"best": "O(n)", "average": "O(n^2)", "worst": "O(n^2)"}, "space": "O(1)"},
    "selection": {"time": {"best": "O(n^2)", "average": "O(n^2)", "worst": "O(n^2)"}, "space": "O(1)"},
    "insertion": {"time": {"best": "O(n)", "average": "O(n^2)", "worst": "O(n^2)"}, "space": "O(1)"},
    "merge": {"time": {"best": "O(n log n)", "average": "O(n log n)", "worst": "O(n log n)"}, "space": "O(n)"},
    "quick": {"time": {"best": "O(n log n)", "average": "O(n log n)", "worst": "O(n^2)"}, "space": "O(log n)"},
}


def bubble_sort(arr):
    a = arr.copy()
    steps = []
    n = len(a)
    for i in range(n):
        for j in range(0, n - i - 1):
            steps.append({"type": "compare", "indices": [j, j + 1], "array": a.copy()})
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                steps.append({"type": "swap", "indices": [j, j + 1], "array": a.copy()})
    return a, steps


def selection_sort(arr):
    a = arr.copy()
    steps = []
    n = len(a)
    for i in range(n):
        min_idx = i
        for j in range(i + 1, n):
            steps.append({"type": "compare", "indices": [min_idx, j], "array": a.copy()})
            if a[j] < a[min_idx]:
                min_idx = j
        if min_idx != i:
            a[i], a[min_idx] = a[min_idx], a[i]
            steps.append({"type": "swap", "indices": [i, min_idx], "array": a.copy()})
    return a, steps


def insertion_sort(arr):
    a = arr.copy()
    steps = []
    n = len(a)
    for i in range(1, n):
        key = a[i]
        j = i - 1
        while j >= 0:
            steps.append({"type": "compare", "indices": [j, j + 1], "array": a.copy()})
            if a[j] > key:
                a[j + 1] = a[j]
                a[j] = key
                steps.append({"type": "swap", "indices": [j, j + 1], "array": a.copy()})
                j -= 1
            else:
                break
    return a, steps


def merge_sort(arr):
    a = arr.copy()
    steps = []
    tree = {"value": a.copy(), "left": None, "right": None}

    def _merge_sort(sub_arr, node):
        if len(sub_arr) <= 1:
            return sub_arr

        mid = len(sub_arr) // 2
        left_part = sub_arr[:mid]
        right_part = sub_arr[mid:]

        node["left"] = {"value": left_part.copy(), "left": None, "right": None}
        node["right"] = {"value": right_part.copy(), "left": None, "right": None}

        steps.append({"type": "split", "array": sub_arr.copy(), "left": left_part.copy(), "right": right_part.copy()})

        left_sorted = _merge_sort(left_part, node["left"])
        right_sorted = _merge_sort(right_part, node["right"])

        merged = []
        i = j = 0
        while i < len(left_sorted) and j < len(right_sorted):
            steps.append({"type": "compare", "array": left_sorted.copy() + right_sorted.copy(),
                           "values": [left_sorted[i], right_sorted[j]]})
            if left_sorted[i] <= right_sorted[j]:
                merged.append(left_sorted[i])
                i += 1
            else:
                merged.append(right_sorted[j])
                j += 1
        merged.extend(left_sorted[i:])
        merged.extend(right_sorted[j:])

        node["merged"] = merged.copy()
        steps.append({"type": "merge", "array": merged.copy()})
        return merged

    sorted_array = _merge_sort(a, tree)
    return sorted_array, steps, tree


def quick_sort(arr):
    a = arr.copy()
    steps = []
    tree_root = {"value": a.copy(), "pivot": None, "left": None, "right": None}

    def _quick_sort(sub_arr, node):
        if len(sub_arr) <= 1:
            return sub_arr

        pivot = sub_arr[-1]
        node["pivot"] = pivot
        steps.append({"type": "pivot", "array": sub_arr.copy(), "pivot": pivot})

        left_part = []
        right_part = []
        for idx in range(len(sub_arr) - 1):
            steps.append({"type": "compare", "array": sub_arr.copy(), "values": [sub_arr[idx], pivot]})
            if sub_arr[idx] <= pivot:
                left_part.append(sub_arr[idx])
            else:
                right_part.append(sub_arr[idx])

        node["left"] = {"value": left_part.copy(), "pivot": None, "left": None, "right": None}
        node["right"] = {"value": right_part.copy(), "pivot": None, "left": None, "right": None}

        sorted_left = _quick_sort(left_part, node["left"])
        sorted_right = _quick_sort(right_part, node["right"])

        result = sorted_left + [pivot] + sorted_right
        steps.append({"type": "combine", "array": result.copy()})
        return result

    sorted_array = _quick_sort(a, tree_root)
    return sorted_array, steps, tree_root


@app.get("/")
def root():
    return {"message": "Sorting Visualizer API is running"}


@app.post("/generate")
def generate_array(req: GenerateRequest):
    if req.size < 1 or req.size > 100:
        return {"error": "Size must be between 1 and 100"}
    array = [random.randint(req.min_val, req.max_val) for _ in range(req.size)]
    return {"array": array}


@app.post("/sort")
def sort_array(req: SortRequest):
    algo = req.algorithm.lower()
    arr = req.array

    if not arr:
        return {"error": "Array cannot be empty"}

    if algo not in COMPLEXITY:
        return {"error": f"Unknown algorithm '{algo}'. Choose from: bubble, selection, insertion, merge, quick"}

    tree = None

    if algo == "bubble":
        sorted_arr, steps = bubble_sort(arr)
    elif algo == "selection":
        sorted_arr, steps = selection_sort(arr)
    elif algo == "insertion":
        sorted_arr, steps = insertion_sort(arr)
    elif algo == "merge":
        sorted_arr, steps, tree = merge_sort(arr)
    elif algo == "quick":
        sorted_arr, steps, tree = quick_sort(arr)

    return {
        "original_array": arr,
        "sorted_array": sorted_arr,
        "algorithm": algo,
        "time_complexity": COMPLEXITY[algo]["time"],
        "space_complexity": COMPLEXITY[algo]["space"],
        "total_steps": len(steps),
        "steps": steps,
        "tree": tree,
    }