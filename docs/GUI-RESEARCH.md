# GUI symulatora: wyniki researchu (31.12.2026)

**Jak czytać.** Dokumentację Roblox czytałem z oficjalnego repozytorium [Roblox/creator-docs](https://github.com/Roblox/creator-docs) (commit `8eb1ea0`, 30.12.2026); linki prowadzą do stron, które z niego powstają.
Oznaczenia: **[społ.]** = blog lub forum, nie Roblox. **[wniosek]** = moja rekomendacja dla tej gry, bez źródła. **[niepotwierdzone]** = nie udało się sprawdzić.
Nie grałem w cudze symulatory ani nie mierzyłem ich ekranów. Układ poniżej to wniosek z zasad, a nie pomiar.

## 1. Układ i konwencje

- Najważniejsza informacja ma być najłatwiejsza do znalezienia, a przyciski mają zależeć od kontekstu. [UI/UX](https://create.roblox.com/docs/production/game-design/ui-ux-design)
- Konwencje: X zamyka okno, szary = nieaktywne, kłódka = zablokowane. Przykład spójności: zamknięcie zawsze czerwone, kwadratowe, w prawym górnym rogu; cena na czerwono, gdy gracza nie stać. [UI/UX](https://create.roblox.com/docs/production/game-design/ui-ux-design)
- Uwagę kierują kolor, rozmiar, pusta przestrzeń, bliskość i ruch, ale używane z umiarem. [UI/UX](https://create.roblox.com/docs/production/game-design/ui-ux-design)
- Sklep: łatwy do znalezienia, wyjaśnia co przedmiot daje, szybko się otwiera i zamyka. [Monetization foundations](https://create.roblox.com/docs/production/game-design/monetization-foundations)
- Okna ofert nie mogą się nakładać. Oferta startowa nie pasuje do pierwszego ładowania gry. [Contextual purchases](https://create.roblox.com/docs/production/game-design/contextual-purchases)
- Pokazuj UI dopiero, gdy jest potrzebne (np. przez pierwsze 2 min tylko licznik i główny przycisk). **[społ.]** [mattqdev](https://mattqdev.github.io/blog/how-to-make-good-roblox-games-with-ux)

Proponowany układ **[wniosek]**:

| Ekran | Rozmieszczenie |
|---|---|
| Lobby | waluty u góry po prawej; po lewej kolumna 4–5 dużych ikon z podpisem (Shop, Upgrades, Gear, Loot, Arenas); duży PLAY na dole na środku |
| Sklep Robux | przepustki na górze, produkty niżej; karta = ikona, nazwa, dokładny efekt, cena |
| Upgrades | wiersz = ikona, poziom, „teraz → następny” (x1.2 → x1.3), koszt, przycisk |
| Gear | siatka po lewej, podgląd i różnica statystyk po prawej; rzadkość = kolor **i** napis |
| Areny | 3 karty; zablokowana ma kłódkę i postęp „Wave 63/100” |
| W rundzie | u góry pasek „Wave N”, znacznik bossa co 25 fal; czerwony EXIT w prawym górnym rogu + potwierdzenie; bez sklepu |

- Kropkę na przycisku pokazuj tylko, gdy jest coś nowego albo gracza stać na ulepszenie. **[wniosek]**
- Liczby: do 999 999 z przecinkami lub skrót od 1 000: `1.23K`, `45.6M`, `7.89B`, `T`, `Qa`, `Qi`; zaokrąglaj w dół, żeby UI nie obiecywał kwoty, której gracz nie ma. **[wniosek]**; skróty są powszechne na forum **[społ.]**, przykład: [Number Abbreviation](https://devforum.roblox.com/t/number-abbreviation-system/698058)

### Animacje i dźwięk (wartości startowe, nie norma)

| Element | Wartość | Źródło |
|---|---|---|
| Większość tweenów | 0,15–0,35 s, Quad/Quint Out | **[społ.]** [skill roblox-ui-animation](https://unpkg.com/roblox-mcp-pro@1.0.51/.agents/skills/roblox-ui-animation/SKILL.md) |
| Hover / wciśnięcie | skala 1,12 w ok. 0,15 s Back Out / 0,95 | jw. |
| Okno: otwarcie / zamknięcie | 0,30 s Back Out / 0,20 s Quad In | jw. |
| Kolejne wiersze listy | przesunięcie 0,05 s | jw. |
| Klik „pop” | 0,10 s w górę + 0,08 s w dół; reakcja poniżej 200 ms | **[społ.]** [mattqdev](https://mattqdev.github.io/blog/how-to-make-good-roblox-games-with-ux) |
| Pływające liczby | życie 0,8–1,2 s, większe dla większych kwot | **[społ.]** [RoWatcher](https://rowatcher.com/news/the-simulator-blueprint-how-every-hit-game-is-built) |
| Dźwięk zbierania | poniżej 100 ms | jw. |

- Skalę animuj przez `UIScale`: skaluje też dzieci, `UIStroke` i `UICorner`. [Size modifiers](https://create.roblox.com/docs/ui/size-modifiers)
- Przy roju zombie łącz trafienia w jedną liczbę i ogranicz liczbę jednoczesnych dźwięków. **[wniosek]**
- Przy `GuiService.ReducedMotionEnabled = true` ogranicz lub usuń ruch UI. [Accessibility](https://create.roblox.com/docs/production/publishing/accessibility)

### Co zatrzymuje graczy bez sztuczek

- Do zabawy najlepiej w 5 minut lub szybciej; po pierwszej pętli moment radości i podgląd dalszego postępu. D7 zależy od celów krótkich i długich, różnorodności i balansu. [Retention](https://create.roblox.com/docs/production/analytics/retention)
- Niskie progi pierwszych poziomów oraz widoczne cele krótkie, średnie i długie. [Onboarding](https://create.roblox.com/docs/production/game-design/onboarding)
- Każde nowe źródło waluty potrzebuje miejsca, w którym się ją wydaje. [Virtual economies](https://create.roblox.com/docs/production/game-design/balance-virtual-economies)
- Pierwszy prestiż po ok. 30–60 min, następna strefa w 1–2 sesje; autor nie podaje źródeł. **[społ.]** [RoWatcher](https://rowatcher.com/news/the-simulator-blueprint-how-every-hit-game-is-built)

## 2. Telefon, skalowanie, pad

- Interaktywny `ScreenGui`: `ScreenInsets = CoreUISafeInsets`. `DeviceSafeInsets` nie omija przycisków Roblox; `None` tylko dla tła. `TopbarSafeInsets` to obszar w górnym pasku. [ScreenInsets](https://create.roblox.com/docs/reference/engine/enums/ScreenInsets)
- Lewy i prawy dolny róg zajmują sterowanie i skok: nie kładź tam ważnych rzeczy. Własny przycisk akcji ustawiaj względem `JumpButton` (przykład Roblox: 0,8 jego rozmiaru, 20 px w lewo). [Position and size](https://create.roblox.com/docs/ui/position-and-size)
- Dokładne domyślne rozmiary gałki i skoku: **[niepotwierdzone]**. Odczytaj je w grze.
- Roblox nie podaje minimalnego celu dotyku w pikselach. Google: co najmniej 48×48 dp i 8 dp odstępu. [Android](https://support.google.com/accessibility/android/answer/7101858?hl=en) WCAG 2.2 AA: minimum 24×24 px CSS. [W3C](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) Przyjmij 48 px po przeskalowaniu **[wniosek]**; 44 pt Apple: **[niepotwierdzone]**.
- Rozmiar ekranu bierz z `GuiService.ViewportDisplaySize` (`Small`/`Medium`/`Large`), a sposób sterowania z `UserInputService.PreferredInput`; nie zgaduj po pikselach. [Cross-platform](https://create.roblox.com/docs/projects/cross-platform)
- Pozycje w Scale + `AnchorPoint`, ikony z `UIAspectRatioConstraint`, na małym ekranie chowaj mniej ważne przyciski. [Cross-platform](https://create.roblox.com/docs/projects/cross-platform), [Adaptive design](https://create.roblox.com/docs/production/publishing/adaptive-design)
- `UITextSizeConstraint.MinTextSize` nie mniej niż 9. [Size modifiers](https://create.roblox.com/docs/ui/size-modifiers) W praktyce celuj w 14+ **[wniosek]**.
- `TextScaled` ignoruje ustawienie `PreferredTextSize` gracza. Długie opisy rób więc bez `TextScaled`. [Accessibility](https://create.roblox.com/docs/production/publishing/accessibility)
- Pad: po otwarciu okna ustaw `GuiService.SelectedObject`, a po zamknięciu przywróć poprzedni **[wniosek]**; okno `SelectionGroup = true` i `SelectionBehavior… = Stop`, żeby wybór nie uciekał. [GuiService](https://create.roblox.com/docs/reference/engine/classes/GuiService), [GuiBase2d](https://create.roblox.com/docs/reference/engine/classes/GuiBase2d)

## 3. Zasady Roblox i API

### Losowość i szczęście (najważniejsze ryzyko tej gry)

- Płatny losowy przedmiot to też zakup pośredni: Robux → waluta → losowanie. Do tej kategorii należą także **wzmocnienia szczęścia**. [Paid random items](https://create.roblox.com/docs/production/monetization/paid-random-items)
- Przed zakupem pokaż wszystkie wyniki i szanse w procentach, razem 100%. Sama ikona (i) nie wystarcza: potrzebny napis „Info” lub „Details”. (jw.)
- Efekt płatnego szczęścia podaj liczbowo, a pokazywane szanse aktualizuj, gdy działa. (jw.)
- Przy `PolicyService:GetPolicyInfoForPlayerAsync(player).ArePaidRandomItemsRestricted == true` zablokuj, ukryj albo zamień na wynik nielosowy. (jw.)
- Loot zdobyty samą grą, bez Robuxów i kupionej waluty, nie wymaga podania szans. (jw.)
- **Rekomendacja [wniosek]:** nie sprzedawaj za Robuxy szczęścia, skrzyń ani waluty, za którą kupuje się szczęście. Jeśli sprzedajecie Money, luck kupujcie za osobną, niesprzedawaną walutę (np. boss tokens). Szanse z bossów i tak pokażcie.

### Uczciwa sprzedaż

- Zakazane: stała „promocja” na tę samą cenę, bardzo krótka presja, fałszywy brak towaru, licznik nieprawdziwy lub sam startujący od nowa dla tego samego przedmiotu. [Monetization: Guidelines](https://create.roblox.com/docs/production/monetization)
- Zamiast „GET IT NOW” / „LAST CHANCE” Roblox zaleca „View Item” / „See Price” / „Open Shop”. (jw.)
- Ogólny zakaz treści wprowadzających w błąd jest też w [Community Standards](https://about.roblox.com/community-standards); streszczenie tej strony nie wykazało osobnej wzmianki o licznikach.

### Zakupy i ceny

- Pass = zakup jednorazowy, developer product = wielokrotny. [Passes](https://create.roblox.com/docs/production/monetization/passes), [Developer products](https://create.roblox.com/docs/production/monetization/developer-products)
- Produkty przyznaje tylko serwer w jednym `MarketplaceService.ProcessReceipt`, nigdy `PromptProductPurchaseFinished`. Zapisz `PurchaseId`, bo callback może się powtórzyć (nawet na dwóch serwerach); `PurchaseGranted` dopiero po zapisie. [MarketplaceService](https://create.roblox.com/docs/reference/engine/classes/MarketplaceService)
- Nowsza alternatywa: `BindReceiptHandler` z `Enum.ReceiptDecision`; ma pierwszeństwo przed `ProcessReceipt`. (jw.)
- Cenę pobieraj **na kliencie** przez `GetProductInfoAsync(id, Enum.InfoType.Product | GamePass)` i czytaj `PriceInRobux`; nie wpisuj jej w kod. `GetProductInfo` jest przestarzałe. [Regional pricing](https://create.roblox.com/docs/production/monetization/regional-pricing), [Developer products](https://create.roblox.com/docs/production/monetization/developer-products)
- Ceny regionalne to 30–100% ceny domyślnej, a nowe przedmioty są włączone domyślnie. [Managed pricing](https://create.roblox.com/docs/production/monetization/managed-pricing)
- Okres próbny passa (od 2.12.2026, domyślnie wyłączony): `UserOwnsGamePassAsync` zwraca wtedy `true`. Trwałe nagrody dawaj dopiero po `GetPassOwnershipAsync` → `Owned`. [Passes](https://create.roblox.com/docs/production/monetization/passes) Tej metody nie ma jeszcze w spisie klasy MarketplaceService; dokładna sygnatura **[niepotwierdzone]**.
- Roblox ma własny sklep: `MarketplaceService:OpenShop(player)`. Może uzupełniać nasz. [Shop](https://create.roblox.com/docs/production/monetization/shop)
- Subskrypcja: miesięczna, od 49 Robux, pokaż cenę i okres, sprawdź `IsEligibleToPurchaseSubscription`. Na start zbędna **[wniosek]**. [Subscriptions](https://create.roblox.com/docs/production/monetization/subscriptions)
- Ikona Robux: `utf8.char(0xE002)`. Tylko źródło **[społ.]**; część osób zgłasza złe znaki na telefonach. [DevForum](https://devforum.roblox.com/t/premium-verified-and-robux-unicode-characters/2175425) Bezpieczniej: własny `ImageLabel` lub napis „Robux” **[wniosek]**.

### Co działa w UI

- `UIStroke`: `StrokeSizingMode = ScaledSize` (część krótszego boku, a dla tekstu część rozmiaru fontu), `LineJoinMode` = `Round`/`Bevel`/`Miter`, `BorderStrokePosition`, `BorderOffset`; `UIGradient` jako dziecko daje gradient obrysu. [Appearance modifiers](https://create.roblox.com/docs/ui/appearance-modifiers) W pełni wydane w grudniu 2025. [Recap](https://devforum.roblox.com/t/weekly-recap-december-1-5-2025/4122180)
- `UIShadow`: `BlurRadius` (UDim), `Offset`/`Spread` (UDim2), `Color`, `Transparency`, `ZIndex` tylko ujemny. [UIShadow](https://create.roblox.com/docs/reference/engine/classes/UIShadow) Nowsze `Mode`, `Inset`, `ShowBehindParent` i gradient były w połowie października w becie bez publikacji [Recap](https://devforum.roblox.com/t/weekly-recap-october-12-18-2026/4938638); tytuł [wątku](https://devforum.roblox.com/t/full-release-upgraded-uishadow-capabilities/4934553) mówi „Full Release”, ale treści nie dało się otworzyć (przerwa techniczna) **[niepotwierdzone]**.
- `UIGradient.Type`: `Linear`, `Radial`, `Elliptical`, `Conical`; `UICorner` ma osobne promienie rogów. [Appearance modifiers](https://create.roblox.com/docs/ui/appearance-modifiers)
- `UIFlexItem` działa z `UIListLayout`. [UIFlexItem](https://create.roblox.com/docs/reference/engine/classes/UIFlexItem) Ramki z obrazka: `ScaleType = Slice` + `SliceCenter`. [9-slice](https://create.roblox.com/docs/ui/9-slice)
- `ParticleEmitter2D`: w listopadzie 2026 tylko beta Studio, bez publikacji. Nie używać. [Recap](https://devforum.roblox.com/t/weekly-recap-november-16%E2%80%9320-2026/4998199)
- Fonty: `rbxasset://fonts/families/FredokaOne.json`, `Montserrat.json`, `LuckiestGuy.json`, `Bangers.json`, `BuilderSans.json` (ta sama ścieżka). `Enum.Font.Gotham*` mapuje się dziś na Montserrat. [Font](https://create.roblox.com/docs/reference/engine/datatypes/Font), [Enum.Font](https://create.roblox.com/docs/reference/engine/enums/Font) Które grubości ma każda rodzina: **[niepotwierdzone]**.
- Rich text: `<font color size weight>`, `<stroke color thickness joins sizing>`; automatyczne tłumaczenie usuwa znaczniki. [Rich text](https://create.roblox.com/docs/ui/rich-text)

## 4. Wydajność UI

- Zmiana jednego elementu unieważnia pamięć podręczną całego `ScreenGui`. Rozdziel UI statyczne i często zmieniane. [DevForum, Static UI](https://devforum.roblox.com/t/static-ui-performance-improvements/222557)
- `CanvasGroup` zużywa dodatkową pamięć tekstur; po przekroczeniu limitu rysuje się pusty. Trzymaj stały rozmiar i `ZIndexBehavior = Sibling`. [CanvasGroup](https://create.roblox.com/docs/reference/engine/classes/CanvasGroup)
- Nie animuj `UIStroke.Thickness` na tekście: zapisuje wiele rozmiarów glifów i może migotać. [Appearance modifiers](https://create.roblox.com/docs/ui/appearance-modifiers)
- `ViewportFrame`: najwyżej jeden animowany naraz, nie animuj jego rozmiaru. **[społ.]** [DevForum](https://devforum.roblox.com/t/viewportframe-performance-issues-for-displaying-items/1798310) W siatce broni używaj obrazków, a 3D tylko w podglądzie **[wniosek]**.
- Panele, których gracz nie otworzył, twórz dopiero przy pierwszym użyciu. [Improve performance](https://create.roblox.com/docs/performance-optimization/improve)
- Bezpieczna liczba obrysów, `CanvasGroup` i `ViewportFrame`: nie znalazłem pomiarów **[niepotwierdzone]**. Zmierz na słabym telefonie w MicroProfilerze.
