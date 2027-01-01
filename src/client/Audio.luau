--!strict
-- Dźwięki i muzyka. Głosy powstają przed grą i są używane w kółko; limity i odstępy
-- z src/shared/Sounds.luau pilnują, żeby 120 zombie nie zmieniło się w hałas.
-- Muzyka idzie za miejscem gracza (atrybuty Phase, Arena, Boss).
local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Sounds = require(Shared:WaitForChild("Sounds"))
local Data = require(script.Parent:WaitForChild("Data"))

local NEAR, FAR = 16, 130
-- Tyle dźwięków walki naraz; ponad to nowe przepadają, bo i tak nic by nie było słychać.
local MAX_WORLD_VOICES = 18
local HOLD = 0.35
-- Plik, który wczytał się później niż po tylu sekundach, już nie pasuje do obrazu.
local LATE = 0.4
local CLIMB_SECONDS = 0.7
-- Kolejny taki sam dźwięk w tłumie jest cichszy.
local CROWD = 0.85
local WARNING_DELAY = 1
local UNLOCK_DELAY = 0.9
-- Przycisk Exit też kończy rundę, a to nie jest śmierć.
local EXIT_SECONDS = 5

type Voice = { sound: Sound, point: Attachment?, at: number }
type Bank = {
	name: string,
	entry: Sounds.Effect,
	id: number,
	start: number,
	flat: { Voice },
	world: { Voice },
	last: number,
	streak: number,
}
type Deck = { sound: Sound, on: boolean, waiting: number?, at: number }
type Track = {
	entry: Sounds.Music,
	id: number,
	from: number,
	to: number?,
	decks: { Deck },
	active: number,
	leaving: Deck?,
	level: number,
	running: boolean,
	begun: boolean,
}

local Audio = {}

local player = Players.LocalPlayer
local random = Random.new()
local started = false
local musicGroup: SoundGroup? = nil
local sfxGroup: SoundGroup? = nil
local muffler: EqualizerSoundEffect? = nil
local emitter: Part? = nil
local banks: { [string]: Bank } = {}
local tracks: { [string]: Track } = {}
local lateVoices: { Voice } = {}

local musicVolume, sfxVolume = 1, 1
local duck, muffle = 1, 0
local duckUntil = 0
local introUntil = 0
local forced: string? = nil

-- Przygotowanie -----------------------------------------------------------

local function assetId(id: number): string
	return if id == 0 then "" else `rbxassetid://{id}`
end

local function groups(): (SoundGroup, SoundGroup, Part)
	local music, sfx, part = musicGroup, sfxGroup, emitter
	if music and sfx and part then
		return music, sfx, part
	end
	music = Instance.new("SoundGroup")
	music.Name = "Music"
	music.Volume = musicVolume
	local filter = Instance.new("EqualizerSoundEffect")
	filter.Name = "Muffle"
	filter.LowGain, filter.MidGain, filter.HighGain = 0, 0, 0
	filter.Enabled = false
	filter.Parent = music
	music.Parent = SoundService

	sfx = Instance.new("SoundGroup")
	sfx.Name = "Sfx"
	sfx.Volume = sfxVolume
	sfx.Parent = SoundService

	-- Jedna część niesie punkty wszystkich dźwięków z areny.
	part = Instance.new("Part")
	part.Name = "AudioPoints"
	part.Size = Vector3.one
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.CFrame = CFrame.identity
	part.Parent = workspace
	musicGroup, sfxGroup, muffler, emitter = music, sfx, filter, part
	return music, sfx, part
end

local function addVoice(bank: Bank, isWorld: boolean): Voice
	local _, sfx, part = groups()
	local sound = Instance.new("Sound")
	sound.Name = bank.name
	sound.SoundGroup = sfx
	sound.SoundId = assetId(bank.id)
	local point: Attachment? = nil
	if isWorld then
		sound.RollOffMode = Enum.RollOffMode.InverseTapered
		sound.RollOffMinDistance = bank.entry.near or NEAR
		sound.RollOffMaxDistance = bank.entry.far or FAR
		local place = Instance.new("Attachment")
		place.Name = bank.name
		place.Parent = part
		sound.Parent = place
		point = place
	else
		sound.Parent = sfx
	end
	local voice: Voice = { sound = sound, point = point, at = -math.huge }
	table.insert(if isWorld then bank.world else bank.flat, voice)
	return voice
end

local function bankOf(name: string): Bank?
	local known = banks[name]
	if known then
		return known
	end
	local entry = Sounds.Effects[name]
	if not entry or entry.id == 0 then
		return nil
	end
	local bank: Bank = {
		name = name,
		entry = entry,
		id = entry.id,
		start = entry.start or 0,
		flat = {},
		world = {},
		last = -math.huge,
		streak = 0,
	}
	banks[name] = bank
	return bank
end

local function trackOf(name: string): Track?
	local known = tracks[name]
	if known then
		return known
	end
	local entry = Sounds.Music[name]
	if not entry or entry.id == 0 then
		return nil
	end
	local music = groups()
	local decks: { Deck } = {}
	for i = 1, 2 do
		local sound = Instance.new("Sound")
		sound.Name = `{name}{i}`
		sound.SoundGroup = music
		sound.SoundId = assetId(entry.id)
		sound.Volume = 0
		sound.Parent = music
		decks[i] = { sound = sound, on = false, waiting = nil, at = 0 }
	end
	local track: Track = {
		entry = entry,
		id = entry.id,
		from = entry.from,
		to = entry.to,
		decks = decks,
		active = 1,
		leaving = nil,
		level = 0,
		running = false,
		begun = false,
	}
	tracks[name] = track
	return track
end

-- Efekty ------------------------------------------------------------------

local function listenerPosition(): Vector3?
	local camera = workspace.CurrentCamera
	return if camera then camera.CFrame.Position else nil
end

local function worldVoices(): number
	local count = 0
	for _, bank in banks do
		for _, voice in bank.world do
			if voice.sound.IsPlaying then
				count += 1
			end
		end
	end
	return count
end

local function pitchOf(bank: Bank, now: number): number
	local entry = bank.entry
	local pitch = random:NextNumber(entry.pitch.min, entry.pitch.max)
	local climb = entry.climb
	if climb then
		bank.streak = if now - bank.last <= CLIMB_SECONDS then bank.streak + 1 else 0
		pitch += math.min(bank.streak * climb.step, climb.max)
	end
	return pitch
end

-- Bez `position` dźwięk gra „w uszach”; `position` jest w układzie świata.
function Audio.play(name: string, position: Vector3?)
	local bank = bankOf(name)
	if not bank then
		return
	end
	local entry = bank.entry
	local now = os.clock()
	if now - bank.last < entry.gap then
		return
	end
	if position then
		local ear = listenerPosition()
		if ear and (position - ear).Magnitude > (entry.far or FAR) then
			return
		end
	end

	local isWorld = position ~= nil
	local free: Voice? = nil
	local oldest: Voice? = nil
	local playing = 0
	for _, list in { bank.flat, bank.world } do
		for _, voice in list do
			if voice.sound.IsPlaying then
				playing += 1
				if not oldest or voice.at < oldest.at then
					oldest = voice
				end
			elseif not free and (voice.point ~= nil) == isWorld then
				free = voice
			end
		end
	end
	if playing >= entry.limit and oldest then
		if now - oldest.at < (entry.hold or HOLD) then
			return
		end
		oldest.sound:Stop()
		playing -= 1
		if (oldest.point ~= nil) == isWorld then
			free = oldest
		end
	elseif isWorld and entry.world and not entry.near and worldVoices() >= MAX_WORLD_VOICES then
		return -- wybuchy i bossowie (mają `near`) grają zawsze
	end

	local voice = free or addVoice(bank, isWorld)
	local sound = voice.sound
	if voice.point and position then
		voice.point.WorldPosition = position
	end
	sound.PlaybackSpeed = pitchOf(bank, now)
	sound.Volume = entry.volume * CROWD ^ playing
	bank.last = now
	voice.at = now
	sound:Play()
	if bank.start > 0 then
		sound.TimePosition = bank.start
	end
	if not sound.IsLoaded then
		table.insert(lateVoices, voice)
	end
end

local function dropLate(now: number)
	for i = #lateVoices, 1, -1 do
		local voice = lateVoices[i]
		local isLate = now - voice.at > LATE
		if voice.sound.IsLoaded or isLate then
			if not voice.sound.IsLoaded then
				voice.sound:Stop()
			end
			table.remove(lateVoices, i)
		end
	end
end

-- Muzyka ------------------------------------------------------------------

-- Utwór gra do zmiany miejsca; "" wraca do muzyki miejsca, nieznana nazwa to cisza.
function Audio.music(name: string)
	forced = if name ~= "" then name else nil
end

local function placeMusic(): string
	local phase = player:GetAttribute("Phase")
	local arena = player:GetAttribute("Arena")
	local boss = player:GetAttribute("Boss")
	if phase == "Results" then
		return "results"
	elseif phase ~= "Playing" and phase ~= "Dead" then
		return "lobby"
	elseif type(boss) == "string" and boss ~= "" then
		return "boss"
	end
	return if type(arena) == "string" and arena ~= "" then arena else "lobby"
end

local function launch(deck: Deck, position: number)
	deck.on = true
	deck.waiting = position
end

local function halt(deck: Deck)
	deck.on = false
	deck.waiting = nil
	deck.sound:Stop()
end

local function setVolume(sound: Sound, volume: number)
	if math.abs(sound.Volume - volume) > 0.0005 or (volume == 0 and sound.Volume ~= 0) then
		sound.Volume = volume
	end
end

local function resume(track: Track)
	track.running = true
	if track.entry.restart or not track.begun then
		track.begun = true
		track.leaving = nil
		for _, deck in track.decks do
			halt(deck)
		end
		launch(track.decks[track.active], track.from)
		return
	end
	for _, deck in track.decks do
		if deck.on and not deck.waiting then
			deck.at = os.clock()
			deck.sound:Resume()
		end
	end
end

local function suspend(track: Track)
	track.running = false
	for _, deck in track.decks do
		if deck.on and not deck.waiting then
			deck.sound:Pause()
		end
	end
end

local function startWaiting(deck: Deck, now: number)
	local position = deck.waiting
	if position and deck.sound.IsLoaded then
		deck.waiting = nil
		deck.at = now
		deck.sound:Play()
		deck.sound.TimePosition = position
	end
end

local function updateTrack(track: Track, isWanted: boolean, fade: number, dt: number, now: number)
	if isWanted and not track.running then
		resume(track)
	elseif not track.running then
		return
	end
	for _, deck in track.decks do
		startWaiting(deck, now)
	end

	local deck = track.decks[track.active]
	local step = dt / fade
	if not isWanted then
		track.level = math.max(0, track.level - step)
		if track.level == 0 then
			for _, each in track.decks do
				setVolume(each.sound, 0)
			end
			suspend(track)
			return
		end
	elseif not deck.waiting or track.leaving then
		track.level = math.min(1, track.level + step) -- wczytywany utwór nie wskoczy od razu na pełną głośność
	end

	local length = deck.sound.TimeLength
	local finish = track.to or length
	if length > 0 then
		finish = math.min(finish, length)
	end
	local overlap = math.min(track.entry.overlap, math.max(0.1, (finish - track.from) / 4))
	local leaving = track.leaving
	local blend = 1
	if leaving then
		blend = if deck.waiting then 0 else math.clamp((deck.sound.TimePosition - track.from) / overlap, 0, 1)
		if blend >= 1 then
			halt(leaving)
			track.leaving = nil
			leaving = nil
		end
	elseif not deck.waiting and finish > 0 then
		if deck.sound.TimePosition >= finish - overlap then
			-- Druga kopia zaczyna od początku pętli, a ta w tym czasie cichnie.
			local other = 3 - track.active
			track.leaving = deck
			leaving = deck
			track.active = other
			deck = track.decks[other]
			launch(deck, track.from)
			startWaiting(deck, now)
			blend = 0
		elseif not deck.sound.IsPlaying and now - deck.at > 1 then
			launch(deck, track.from) -- plik skończył się wcześniej, niż mówią dane
		end
	end

	-- Stała moc podczas przejścia.
	local volume = track.entry.volume * math.sin(track.level * math.pi / 2)
	setVolume(deck.sound, volume * math.sin(blend * math.pi / 2))
	if leaving then
		setVolume(leaving.sound, volume * math.cos(blend * math.pi / 2))
	end
end

local function approach(from: number, to: number, speed: number, dt: number): number
	local value = to + (from - to) * math.exp(-speed * dt)
	return if math.abs(value - to) < 0.002 then to else value
end

local function updateMix(dt: number, now: number)
	local music, _, _ = groups()
	local phase = player:GetAttribute("Phase")
	local isPaused = player:GetAttribute("Paused") == true
	local isIntro = player:GetAttribute("Cinematic") == true or (isPaused and now < introUntil)
	local duckTo, muffleTo = 1, 0
	if isIntro then
		duckTo = 0.35
	elseif phase == "Dead" then
		duckTo, muffleTo = 0.6, 1
	elseif isPaused and phase == "Playing" then
		duckTo, muffleTo = 0.6, 0.7
	end
	if now < duckUntil then
		duckTo = math.min(duckTo, 0.45)
	end
	-- Cichnie szybko, wraca łagodnie.
	duck = approach(duck, duckTo, if duckTo < duck then 9 else 2.5, dt)
	muffle = approach(muffle, muffleTo, 7, dt)
	local volume = musicVolume * duck
	if music.Volume ~= volume then
		music.Volume = volume
	end
	local filter = muffler
	if filter then
		local isOn = muffle > 0
		if filter.Enabled ~= isOn then
			filter.Enabled = isOn
		end
		if isOn and filter.HighGain ~= -30 * muffle then
			filter.HighGain = -30 * muffle
			filter.MidGain = -8 * muffle
		end
	end
end

local function update(delta: number)
	local dt = math.min(delta, 0.1)
	local now = os.clock()
	dropLate(now)
	local wanted = forced or placeMusic()
	local entry = Sounds.Music[wanted]
	trackOf(wanted)
	for name, track in tracks do
		updateTrack(track, name == wanted, if entry then entry.fade else 1, dt, now)
	end
	updateMix(dt, now)
end

-- Dźwięki, które Audio włącza samo ----------------------------------------

local function inFight(): boolean
	local phase = player:GetAttribute("Phase")
	return phase == "Playing" or phase == "Dead"
end

local lastWarning = -math.huge
local function warnOfBoss()
	local now = os.clock()
	if now - lastWarning > 8 then
		lastWarning = now
		duckUntil = now + 2
		Audio.play("boss_warning")
	end
end

local function onFx(payload: any)
	if type(payload) ~= "table" or not inFight() then
		return
	end
	if payload.hurt then
		for _, item in payload.hurt do
			if item.userId == player.UserId then
				Audio.play("hurt")
				break
			end
		end
	end
	local cleared, wave = payload.waveCleared, payload.wave
	if type(cleared) == "number" then
		Audio.play("wave_clear")
		if Config.isBossWave(cleared + 1) then
			task.delay(WARNING_DELAY, function()
				if inFight() then
					warnOfBoss()
				end
			end)
		end
	end
	if type(wave) == "number" and not Config.isBossWave(wave) then
		Audio.play("wave_start")
	end
end

local function onPlace()
	local lastPhase: any = player:GetAttribute("Phase")
	local lastArena: any = player:GetAttribute("Arena")
	player:GetAttributeChangedSignal("Phase"):Connect(function()
		local phase = player:GetAttribute("Phase")
		if phase == lastPhase then
			return
		end
		local before = lastPhase
		lastPhase = phase
		-- W pojedynkę runda kończy się w chwili śmierci, bez fazy "Dead".
		local isDefeat = phase == "Results" and Data.sinceAction("exit") > EXIT_SECONDS
		if before == "Playing" and (phase == "Dead" or isDefeat) then
			Audio.play("death")
		end
		if phase ~= "Playing" or before ~= "Dead" then
			forced = nil
		end
	end)
	player:GetAttributeChangedSignal("Arena"):Connect(function()
		local arena = player:GetAttribute("Arena")
		if arena == lastArena then
			return
		end
		lastArena = arena
		forced = nil
		if type(arena) == "string" and arena ~= "" then
			Audio.play("portal")
		end
	end)
end

local function onProfiles()
	local unlocked: { [string]: boolean }? = nil
	Data.onProfile(function(profile)
		local settings = profile.settings
		local music, sfx = settings.music, settings.sfx
		musicVolume = if type(music) == "number" then math.clamp(music, 0, 1) else 1
		sfxVolume = if type(sfx) == "number" then math.clamp(sfx, 0, 1) else 1
		local musicOut, sfxOut = groups()
		musicOut.Volume = musicVolume * duck
		sfxOut.Volume = sfxVolume

		local before = unlocked
		local now: { [string]: boolean } = {}
		local isNew = false
		for arena, value in profile.unlocked do
			if value then
				now[arena] = true
				isNew = isNew or (before ~= nil and not before[arena])
			end
		end
		unlocked = now
		if isNew then
			-- Po fanfarze za ukończoną falę.
			task.delay(UNLOCK_DELAY, function()
				Audio.play("unlock")
			end)
		end
	end)
end

-- Wczytywanie w tle -------------------------------------------------------

local function useBackup(id: string)
	for name, bank in banks do
		local backup = bank.entry.backup
		if backup and tostring(bank.id) == id and bank.id ~= backup then
			warn(`Audio: {name}: {id} się nie wczytał, gra zapasowy {backup}`)
			bank.id = backup
			bank.start = bank.entry.backupStart or 0
			for _, list in { bank.flat, bank.world } do
				for _, voice in list do
					voice.sound.SoundId = assetId(backup)
				end
			end
		end
	end
	for name, track in tracks do
		local backup = track.entry.backup
		if backup and tostring(track.id) == id and track.id ~= backup then
			warn(`Audio: {name}: {id} się nie wczytał, gra zapasowy {backup}`)
			track.id = backup
			track.from = 0
			track.to = nil
			track.leaving = nil
			for _, deck in track.decks do
				halt(deck)
				deck.sound.SoundId = assetId(backup)
			end
			if track.running then
				launch(track.decks[track.active], 0)
			else
				track.begun = false
			end
		end
	end
end

local function preload(effects: { string }, music: { string })
	local list: { Instance } = {}
	for _, name in effects do
		local bank = bankOf(name)
		if bank then
			local isWorld = bank.entry.world == true
			local voices = if isWorld then bank.world else bank.flat
			while #voices < bank.entry.limit do
				addVoice(bank, isWorld)
			end
			table.insert(list, voices[1].sound)
		end
	end
	for _, name in music do
		local track = trackOf(name)
		if track then
			table.insert(list, track.decks[1].sound)
		end
	end
	if #list == 0 then
		return
	end
	local ok, problem = pcall(function()
		ContentProvider:PreloadAsync(list, function(content: any, status: Enum.AssetFetchStatus)
			local id = string.match(tostring(content), "%d+$")
			if id and status == Enum.AssetFetchStatus.Failure then
				useBackup(id)
			end
		end)
	end)
	if not ok then
		warn(`Audio: {problem}`)
	end
end

local function preloadAll()
	local ui: { string }, other: { string } = {}, {}
	for name in Sounds.Effects do
		table.insert(if string.sub(name, 1, 3) == "ui_" then ui else other, name)
	end
	-- Najpierw to, co słychać w lobby.
	preload(ui, { "lobby" })
	preload(other, {})
	preload({}, { "City", "boss", "results" })
	preload({}, { "Frost", "Inferno" })
end

function Audio.start()
	if started then
		return
	end
	started = true
	groups()
	Data.start()
	onProfiles()
	onPlace()
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local fx = remotes:WaitForChild("Fx") :: RemoteEvent
	local bossIntro = remotes:WaitForChild("BossIntro") :: RemoteEvent
	fx.OnClientEvent:Connect(onFx)
	bossIntro.OnClientEvent:Connect(function(intro: any)
		local seconds = if type(intro) == "table" and type(intro.seconds) == "number" then intro.seconds else 0
		introUntil = os.clock() + seconds
		if seconds > Config.BossIntroSeconds - 1 then
			warnOfBoss() -- zwykle zagrał już w przerwie przed falą
		end
	end)
	RunService.Heartbeat:Connect(update)
	task.spawn(preloadAll)
end

return Audio
