--!strict
-- Lighting of every place. The game applies a look when the player changes place.

type Props = { [string]: any }
export type Look = {
	Lighting: Props,
	Atmosphere: Props,
	ColorCorrection: Props,
	Bloom: Props,
	Sky: Props?,
}

local rgb = Color3.fromRGB

local Looks: { [string]: Look } = {
	-- Bright toy world, clear blue sky.
	Lobby = {
		Lighting = {
			Ambient = rgb(120, 125, 140),
			OutdoorAmbient = rgb(150, 155, 170),
			ColorShift_Top = rgb(35, 28, 12),
			ColorShift_Bottom = rgb(0, 0, 0),
			Brightness = 2.4,
			ClockTime = 14,
			GeographicLatitude = 30,
			ExposureCompensation = 0,
			EnvironmentDiffuseScale = 0.5,
			EnvironmentSpecularScale = 0.3,
		},
		Atmosphere = { Density = 0.18, Offset = 0.1, Color = rgb(200, 225, 255), Decay = rgb(120, 160, 220), Glare = 0, Haze = 0.6 },
		ColorCorrection = { Brightness = 0.02, Contrast = 0.06, Saturation = 0.18, TintColor = rgb(255, 252, 244) },
		Bloom = { Intensity = 0.35, Size = 18, Threshold = 1.6 },
		Sky = { CelestialBodiesShown = false, StarCount = 0 },
	},
	-- Dusty late afternoon.
	City = {
		Lighting = {
			Ambient = rgb(92, 90, 104),
			OutdoorAmbient = rgb(122, 116, 124),
			ColorShift_Top = rgb(48, 26, 6),
			ColorShift_Bottom = rgb(0, 0, 0),
			Brightness = 2.3,
			ClockTime = 16.4,
			GeographicLatitude = 35,
			ExposureCompensation = 0.05,
			EnvironmentDiffuseScale = 0.4,
			EnvironmentSpecularScale = 0.3,
		},
		Atmosphere = { Density = 0.34, Offset = 0.15, Color = rgb(222, 186, 152), Decay = rgb(140, 104, 88), Glare = 0.2, Haze = 1.9 },
		ColorCorrection = { Brightness = 0, Contrast = 0.1, Saturation = 0.08, TintColor = rgb(255, 245, 232) },
		Bloom = { Intensity = 0.4, Size = 20, Threshold = 1.5 },
		Sky = { CelestialBodiesShown = true, StarCount = 0 },
	},
	-- Cold, low sun, blue shadows.
	Frost = {
		Lighting = {
			Ambient = rgb(92, 110, 142),
			OutdoorAmbient = rgb(118, 138, 172),
			ColorShift_Top = rgb(10, 18, 34),
			ColorShift_Bottom = rgb(0, 0, 0),
			Brightness = 1.8,
			ClockTime = 8.2,
			GeographicLatitude = 55,
			ExposureCompensation = -0.1,
			EnvironmentDiffuseScale = 0.45,
			EnvironmentSpecularScale = 0.5,
		},
		Atmosphere = { Density = 0.38, Offset = 0.1, Color = rgb(188, 214, 240), Decay = rgb(96, 130, 184), Glare = 0, Haze = 2 },
		ColorCorrection = { Brightness = 0, Contrast = 0.12, Saturation = 0.1, TintColor = rgb(236, 245, 255) },
		Bloom = { Intensity = 0.5, Size = 22, Threshold = 1.4 },
		Sky = { CelestialBodiesShown = false, StarCount = 800 },
	},
	-- Red night lit by lava.
	Inferno = {
		Lighting = {
			Ambient = rgb(178, 138, 130),
			OutdoorAmbient = rgb(198, 152, 140),
			ColorShift_Top = rgb(60, 20, 4),
			ColorShift_Bottom = rgb(40, 12, 0),
			Brightness = 2.2,
			ClockTime = 17.7,
			GeographicLatitude = 20,
			ExposureCompensation = 0.45,
			EnvironmentDiffuseScale = 0.25,
			EnvironmentSpecularScale = 0.2,
		},
		Atmosphere = { Density = 0.3, Offset = 0, Color = rgb(150, 66, 44), Decay = rgb(70, 22, 22), Glare = 0.3, Haze = 2.4 },
		ColorCorrection = { Brightness = 0.02, Contrast = 0.1, Saturation = 0.14, TintColor = rgb(255, 236, 224) },
		Bloom = { Intensity = 0.7, Size = 26, Threshold = 1.2 },
		Sky = { CelestialBodiesShown = false, StarCount = 0 },
	},
}

return Looks
