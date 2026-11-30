"""ZPW KON02 - wykrywanie osob: OpenCV HOG + SVM.

Poprawka: wyswietla i zapisuje ramki dla KAZDEJ badanej rozdzielczosci,
a nie tylko dla 640x360. Detektor i progi pozostaja takie jak w
poprzednim programie (winStride=8, padding=8, scale=1.05, NMS=0.5/0.3).

Przyklady:
  python wykrywanie_osob.py
  python wykrywanie_osob.py --camera 1
  python wykrywanie_osob.py --image "C:\\obrazy\\ludzie.jpg"
  python wykrywanie_osob.py --image "C:\\obrazy\\ludzie.jpg" --no-display
"""

import argparse
import csv
import sys
import time
from pathlib import Path

import cv2
import numpy as np

SIZES = (1024, 640, 320)
REPEATS = 5


def get_frame_from_camera(index: int):
    if sys.platform == "win32":
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(index)
    else:
        cap = cv2.VideoCapture(index)

    if not cap.isOpened():
        raise RuntimeError(
            f"Nie mozna otworzyc kamery nr {index}. "
            "Sprawdz uprawnienia Windows i inne programy uzywajace kamery."
        )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    print("Podglad kamery: SPACJA = pobierz klatke, ESC = anuluj.")
    try:
        while True:
            ok, raw = cap.read()
            if not ok:
                raise RuntimeError("Kamera nie dostarczyla klatki.")
            preview = raw.copy()
            cv2.putText(preview, "SPACJA = zdjecie | ESC = wyjscie", (15, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.imshow("Kamera - wybierz klatke", preview)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                raise KeyboardInterrupt
            if key == 32:
                # Uzywamy surowej klatki bez napisu z interfejsu.
                return raw
    finally:
        cap.release()
        cv2.destroyAllWindows()


def detect_people(image, hog):
    boxes, weights = hog.detectMultiScale(
        image, winStride=(8, 8), padding=(8, 8), scale=1.05
    )
    if len(boxes) == 0:
        return []
    rectangles = [tuple(int(v) for v in box) for box in boxes]
    scores = [float(w) for w in weights]
    selected = cv2.dnn.NMSBoxes(rectangles, scores,
                               score_threshold=0.5, nms_threshold=0.3)
    if len(selected) == 0:
        return []
    return [rectangles[int(i)] for i in np.asarray(selected).reshape(-1)]


def annotate(image, boxes, width, height):
    shown = image.copy()
    for x, y, w, h in boxes:
        cv2.rectangle(shown, (x, y), (x + w, y + h), (0, 165, 255), 3)
    label = f"{width}x{height}  |  wykrycia: {len(boxes)}"
    cv2.rectangle(shown, (0, 0), (min(width, 400), 34), (25, 25, 25), -1)
    cv2.putText(shown, label, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 2, cv2.LINE_AA)
    return shown


def create_comparison(annotated_by_size):
    """Porownanie 1024 px + (640 px i 320 px) obok siebie."""
    a = annotated_by_size[1024]
    b = annotated_by_size[640]
    c = annotated_by_size[320]
    pad = 12
    header = 52
    total_w = a.shape[1] + b.shape[1] + 3 * pad
    total_h = max(a.shape[0], b.shape[0] + c.shape[0] + pad) + header + 2 * pad
    canvas = np.full((total_h, total_w, 3), (38, 38, 38), dtype=np.uint8)
    cv2.putText(canvas, "WYNIKI DETEKCJI HOG + SVM  |  ESC lub Q = zamknij",
                (pad, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                (255, 255, 255), 2, cv2.LINE_AA)
    y = header + pad
    canvas[y:y + a.shape[0], pad:pad + a.shape[1]] = a
    x = 2 * pad + a.shape[1]
    canvas[y:y + b.shape[0], x:x + b.shape[1]] = b
    y2 = y + b.shape[0] + pad
    canvas[y2:y2 + c.shape[0], x:x + c.shape[1]] = c
    return canvas


def save_image(path, image):
    if not cv2.imwrite(str(path), image):
        raise OSError(f"Nie udalo sie zapisac obrazu: {path}")


def main():
    parser = argparse.ArgumentParser(description="HOG + SVM: wykrywanie osob i pomiary")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--image", help="Obraz JPG/PNG zamiast kamery")
    group.add_argument("--camera", type=int, nargs="?", const=0,
                       help="Numer kamery (domyslnie 0)")
    parser.add_argument("--no-display", action="store_true",
                        help="Bez okna wyniku (np. test automatyczny)")
    args = parser.parse_args()

    out = Path(__file__).resolve().parent / "wyniki"
    out.mkdir(parents=True, exist_ok=True)
    if args.image:
        image = cv2.imread(str(args.image))
        if image is None:
            parser.error(f"Nie mozna odczytac pliku: {args.image}")
    else:
        image = get_frame_from_camera(args.camera if args.camera is not None else 0)

    input_h, input_w = image.shape[:2]
    save_image(out / "klatka_wejsciowa.jpg", image)
    print(f"Klatka wejsciowa: {input_w}x{input_h} px")

    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    measurements = []
    annotated_by_size = {}
    for target_w in SIZES:
        target_h = round(input_h * target_w / input_w)
        resized = cv2.resize(image, (target_w, target_h))
        detect_people(resized, hog)  # przebieg rozgrzewkowy
        start = time.perf_counter()
        boxes = []
        for _ in range(REPEATS):
            boxes = detect_people(resized, hog)
        elapsed_ms = (time.perf_counter() - start) * 1000 / REPEATS
        processing_fps = 1000 / elapsed_ms if elapsed_ms > 0 else float("inf")
        measurements.append({
            "rozdzielczosc": f"{target_w}x{target_h}",
            "wykryte_osoby": len(boxes),
            "prawdziwe_osoby": "",  # podac recznie po ocenie oryginalu
            "ms_na_klatke": f"{elapsed_ms:.2f}",
            "klatki_na_sekunde": f"{processing_fps:.2f}",
        })
        marked = annotate(resized, boxes, target_w, target_h)
        annotated_by_size[target_w] = marked
        save_image(out / f"wynik_{target_w}x{target_h}.png", marked)
        print(f"{target_w}x{target_h}: wykrycia {len(boxes)}, "
              f"{elapsed_ms:.2f} ms/klatke, {processing_fps:.1f} kl/s")

    # Zachowujemy nazwe z poprzedniej wersji, ale teraz zawiera wynik 1024px.
    save_image(out / "wynik_osoby.png", annotated_by_size[1024])
    comparison = create_comparison(annotated_by_size)
    save_image(out / "porownanie_wynikow.png", comparison)

    with (out / "pomiary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(measurements[0].keys()), delimiter=";")
        writer.writeheader()
        writer.writerows(measurements)

    print(f"\nWyniki zapisano: {out}")
    print("ZOBACZ: porownanie_wynikow.png albo wynik_1024x576.png (przy kamerze 16:9).")
    print("Uwaga: wykrycie to niekoniecznie prawdziwa osoba; HOG bywa zawodny")
    print("na bliskich kadrach i przy niepelnej sylwetce. Uzupelnij CSV recznie.")
    print("ms/klatke mierzy tylko detekcje i NMS, nie rzeczywisty FPS kamery.")
    print("Ponowny test nadpisze pliki w folderze wyniki.")

    if not args.no_display:
        window = "Wynik wykrywania osob"
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        w = min(comparison.shape[1], 1250)
        h = round(comparison.shape[0] * w / comparison.shape[1])
        cv2.resizeWindow(window, w, h)
        cv2.imshow(window, comparison)
        print("WYSWIETLONO okno z wynikami. ESC lub Q zamyka okno.")
        while True:
            key = cv2.waitKey(0) & 0xFF
            if key in (27, ord("q"), ord("Q")):
                break
            # Dla wygody pozwalamy zamknac tez dowolnym klawiszem.
            break
        cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAnulowano przez uzytkownika.")
    except (OSError, RuntimeError, cv2.error) as exc:
        print(f"BLAD: {exc}", file=sys.stderr)
        sys.exit(1)
