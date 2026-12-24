function loadYandexMap(container, init, onError) {
    const params = new URLSearchParams({apikey: container.dataset.key, lang: "ru_RU"});
    if (container.dataset.suggestKey) {
        params.set("suggest_apikey", container.dataset.suggestKey);
    }
    const script = document.createElement("script");
    script.src = "https://api-maps.yandex.ru/2.1/?" + params;
    script.async = true;
    script.onload = () => {
        if (window.ymaps) {
            ymaps.ready(() => {
                try {
                    init();
                } catch {
                    onError();
                }
            }, onError);
        } else {
            onError();
        }
    };
    script.onerror = onError;
    document.head.appendChild(script);
}

const houseMap = document.getElementById("house-map");
if (houseMap) {
    const status = document.getElementById("house-map-status");
    loadYandexMap(houseMap, () => {
        const coords = [Number(houseMap.dataset.latitude), Number(houseMap.dataset.longitude)];
        const map = new ymaps.Map(houseMap, {center: coords, zoom: 16, controls: ["zoomControl"]});
        map.behaviors.disable("scrollZoom");
        map.geoObjects.add(new ymaps.Placemark(coords));
        status.textContent = "";
    }, () => {
        houseMap.hidden = true;
        status.textContent = "Карта временно недоступна.";
    });
}

const address = document.getElementById("house-address");
if (address) {
    const container = document.getElementById("admin-map");
    const latitude = document.getElementById("house-latitude");
    const longitude = document.getElementById("house-longitude");
    const status = document.getElementById("admin-map-status");
    const findButton = document.getElementById("find-address");
    const clearButton = document.getElementById("clear-coordinates");
    const ufa = [54.735, 55.958];
    let map;
    let marker;
    let searchId = 0;

    function clearPoint() {
        searchId++;
        latitude.value = "";
        longitude.value = "";
        if (marker) {
            map.geoObjects.remove(marker);
            marker = null;
        }
    }

    function readCoordinates() {
        if (!latitude.value || !longitude.value) return null;
        const lat = Number(latitude.value);
        const lon = Number(longitude.value);
        if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
        return [lat, lon];
    }

    function setPoint(coords, updateFields = true) {
        if (updateFields) {
            latitude.value = coords[0].toFixed(6);
            longitude.value = coords[1].toFixed(6);
        }
        if (!marker) {
            marker = new ymaps.Placemark(coords, {}, {draggable: true});
            map.geoObjects.add(marker);
            marker.events.add("dragend", () => {
                searchId++;
                setPoint(marker.geometry.getCoordinates());
                status.textContent = "Положение метки изменено. Сохраните дом.";
            });
        } else {
            marker.geometry.setCoordinates(coords);
        }
    }

    address.addEventListener("input", () => {
        clearPoint();
        status.textContent = "Адрес изменён. Укажите расположение дома заново.";
    });

    clearButton.addEventListener("click", () => {
        clearPoint();
        status.textContent = "Метка удалена. Сохраните дом, чтобы убрать карту с сайта.";
    });

    async function findAddress() {
        if (!address.value.trim()) {
            status.textContent = "Введите адрес или поставьте метку вручную.";
            return;
        }
        if (!findButton) {
            status.textContent = "Геокодер не настроен. Поставьте метку вручную.";
            return;
        }
        const currentSearch = ++searchId;
        status.textContent = "Ищем адрес…";
        try {
            const response = await fetch("/admin/geocode", {
                method: "POST",
                body: new URLSearchParams({
                    address: address.value.trim(),
                    csrf_token: address.form.elements.csrf_token.value
                })
            });
            const result = await response.json();
            if (currentSearch !== searchId) return;
            if (!response.ok) {
                status.textContent = typeof result.detail === "string" ? result.detail : "Адрес не найден.";
                return;
            }
            const coords = [result.latitude, result.longitude];
            setPoint(coords);
            map.setCenter(coords, result.precision === "exact" ? 17 : 14);
            status.textContent = "Проверьте положение метки. При необходимости переместите её.";
        } catch {
            if (currentSearch === searchId) status.textContent = "Не удалось найти адрес. Укажите точку вручную.";
        }
    }

    function updateFromInputs() {
        searchId++;
        if (!map) return;
        const coords = readCoordinates();
        if (coords) {
            setPoint(coords, false);
            map.setCenter(coords, 16);
        } else if (marker) {
            map.geoObjects.remove(marker);
            marker = null;
        }
    }

    latitude.addEventListener("change", updateFromInputs);
    longitude.addEventListener("change", updateFromInputs);

    if (container) {
        loadYandexMap(container, () => {
            const coords = readCoordinates();
            map = new ymaps.Map(container, {center: coords || ufa, zoom: coords ? 16 : 11, controls: ["zoomControl"]});
            map.behaviors.disable("scrollZoom");
            if (coords) setPoint(coords, false);
            map.events.add("click", event => {
                searchId++;
                setPoint(event.get("coords"));
                status.textContent = "Положение метки изменено. Сохраните дом.";
            });
            status.textContent = "Нажмите на карту или перетащите метку. Координаты можно указать вручную.";
            if (findButton) {
                findButton.disabled = false;
                findButton.addEventListener("click", findAddress);
            }
            if (container.dataset.suggestKey) {
                try {
                    const suggest = new ymaps.SuggestView(address, {
                        boundedBy: [[54.35, 55.25], [55.2, 56.7]],
                        results: 5
                    });
                    suggest.events.add("select", event => {
                        address.value = event.get("item").value;
                        clearPoint();
                        findAddress();
                    });
                } catch {
                    status.textContent = "Подсказки недоступны. Введите адрес или выберите точку на карте.";
                }
            }
        }, () => {
            container.hidden = true;
            if (findButton) findButton.disabled = true;
            status.textContent = "Карта недоступна. Адрес и координаты можно указать вручную.";
        });
    }
}
