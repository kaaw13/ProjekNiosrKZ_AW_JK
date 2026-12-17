# FOSSBot — sterowanie myszą i gestami w ROS 2

Steruj robotem w Gazebo i obserwuj pozycję, prędkość oraz mapę LiDAR na dashboardzie. Tylko tryb gestów wymaga kamery wbudowanej lub USB.

## Instalacja i uruchomienie

Wymagania na Ubuntu obejmują X11 lub XWayland, [Docker Engine z Compose v2](https://docs.docker.com/engine/install/ubuntu/) z obsługą `start_interval` i dostęp do Dockera bez `sudo`. Pierwszy start wymaga internetu. Obraz zawiera ROS 2 Jazzy i Gazebo.

### Terminal 1 — pierwsza instalacja

```bash
sudo apt update
sudo apt install -y git xauth
docker info
docker compose version
git clone https://github.com/kaaw13/ProjekNiosrKZ_AW_JK.git
cd ProjekNiosrKZ_AW_JK
```

Jeśli wersja z Compose jest dostępna tylko na gałęzi `jakub-docker-compose`, przełącz się na nią poleceniem `git switch jakub-docker-compose`.

### Uruchomienie z katalogu projektu

| Tryb | Polecenie |
|---|---|
| Mysz | `bash start_project.sh` |
| Kamera i MediaPipe | `bash start_project.sh --gestures` |

Interfejs otworzy się po pierwszym pomiarze odometrii. Jeśli Gazebo jest wstrzymane, kliknij ▶. Przed zmianą trybu zatrzymaj robota, zakończ projekt przez `Ctrl+C` w terminalu 1 i poczekaj na zamknięcie obu kontenerów.

## Sterowanie i demonstracja

### Mysz

W oknie **FOSSBot | Sterowanie** kliknij u góry, aby jechać do przodu, lub u dołu, aby cofać. **Robot jedzie dalej po puszczeniu przycisku.** Kliknij pas STOP, użyj prawego przycisku myszy lub naciśnij spację.

Na dashboardzie sprawdź, czy prędkość zmienia się z +0,20 m/s na 0 i −0,20 m/s. Wykres pokazuje około 5 s historii. Pozycja X i Y jest podana w metrach. Na mapie trójkąt wskazuje robota i jego kierunek, niebieskie punkty to pomiary LiDAR, a kratka odpowiada 1 m.

Na górnym pasku odczytasz odległość do najbliższej przeszkody w całym skanie LiDAR, również za robotem. Po sekundzie bez aktualizacji panel ukrywa ostatni pomiar.

### Gesty

Pokaż jedną dłoń na wprost kamery. W oknie **FOSSBot | Gesty** sprawdź punkty dłoni i etykietę pod lustrzanym podglądem.

| Gest | Etykieta | Ruch |
|---|---|---|
| **OK** — zetknij kciuk i wskazujący, pozostałe trzy palce wyprostuj | `leftturn` | 1 s obrotu w lewo, 1 s jazdy do przodu, STOP |
| **V** — wyprostuj wskazujący i środkowy, pozostałe zegnij | `rightturn` | 1 s obrotu w prawo, 1 s jazdy do przodu, STOP |
| Tylko wskazujący w górze | `forward` | Jazda do przodu |
| Otwarta dłoń | `back` | Cofanie |
| Zgięte palce i kciuk wysunięty w bok | `left` / `right` | Obrót w stronę kciuka na podglądzie |
| Pięść z przyciągniętym kciukiem lub brak dłoni | `stop` | Zatrzymanie |

Przytrzymaj **OK** przez 2 s, pokaż pięść, potem przytrzymaj **V**. Porównaj kierunki obrotu w Gazebo. Obrót ma prędkość 0,50 rad/s, jazda 0,20 m/s. Czas manewru mierzy zegar komputera. STOP przerywa manewr, a spacja w oknie gestów włącza lub wyłącza pauzę. Gdy przez 0,5 s nie ma nowej klatki, działający węzeł wysyła STOP.

## Jak działa projekt

[Docker Compose](compose.yaml) uruchamia dwa kontenery.

- **drivers** uruchamia Gazebo ze światem `simple_shapes.sdf`, most ROS–Gazebo oraz sterownik FOSSBota. W [trybie gestów](docker/compose.gestures.yaml) [usb_cam](docker/drivers.launch.xml) odczytuje kamerę i publikuje obraz 640 × 480 na `/webcam/image_raw`.
- **application** uruchamia [project.launch.py](ws_fossbot/src/fossbot_educational_description/launch/project.launch.py) z parametrem węzłów `use_sim_time=false`. W obu trybach działają dashboard i przetwarzanie skanów LiDAR. Argument `gestures` wybiera jeden sterownik ruchu.

| Węzeł | Zadanie |
|---|---|
| [clickwindow](ws_fossbot/src/fossbot_educational_navigation/fossbot_educational_navigation/clickwindow.py) | Przy `gestures:=false` zamienia wysokość kliknięcia na prędkość jazdy. |
| [gesture_steering](ws_fossbot/src/fossbot_gesture_control/fossbot_gesture_control/gesture_steering.py) | Przy `gestures:=true` odbiera obraz przez ROS 2, wykrywa 21 punktów dłoni w MediaPipe i dobiera manewr. |
| [fossbot_lidar_node](ws_fossbot/src/fossbot_lidar_processing/fossbot_lidar_processing/fossbot_lidar_node.py) | Wyznacza minimalną odległość ze skanu `/scan` i publikuje wynik na `/lidar_status`. |
| [dashboard](ws_fossbot/src/fossbot_educational_description/fossbot_educational_description/dashboard.py) | Pokazuje pozycję i prędkość z `/odom`, mapę z `/scan` i odległość z `/lidar_status`. |

Sterownik publikuje `geometry_msgs/msg/Twist` na **`/cmd_vel`**. Pole `linear.x` określa prędkość jazdy, a `angular.z` prędkość obrotu. Sterownik symulatora przekazuje polecenia na `/fossbot_sim/cmd_vel`.

## Diagnostyka

**Terminal 2** — podczas działania projektu sprawdź kontenery i obserwuj polecenia ruchu. Zakończ podgląd przez `Ctrl+C`.

```bash
docker ps --filter label=com.docker.compose.project=niodsr
docker exec niodsr-application-1 bash -c 'source /opt/ros/jazzy/setup.bash && ros2 topic echo /cmd_vel'
```

- **Brak kamery** — sprawdź `ls -l /dev/video*` w Ubuntu. Jeśli nie ma urządzeń, podłącz kamerę USB. Konkretną kamerę wybierzesz np. przez `NIODSR_CAMERA=/dev/video2 bash start_project.sh --gestures`.
- **Brak świeżej odometrii** — wznów Gazebo. Jeśli komunikat pozostaje, sprawdź `docker logs --tail 40 niodsr-drivers-1`.
- **Kontrola konfiguracji bez uruchamiania** — użyj `bash start_project.sh --check` lub `bash start_project.sh --gestures --check`. Te polecenia sprawdzają pliki Compose bez otwierania kamery.

## Źródła

Projekt bazuje na [FOSSBotEduSim](https://github.com/LRMPUT/FOSSBotEduSim) i [Lab 08](https://put-jug.github.io/lab-intro-to-robotics/Lab%2008%20-%20Gesture-based%20steering.html). Zobacz [oryginalną instrukcję symulatora](README_FOSSBotEduSim.md), [licencję MIT](LICENSE) oraz [licencje zasobów zewnętrznych](README_FOSSBotEduSim.md#acknowledgements).
