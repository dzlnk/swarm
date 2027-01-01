-- Wirtualny czas i wątki. Czas płynie tylko, gdy test wywoła World:step().
local M = {
	now = 0,
	epoch = 1.7e9, -- czas uniksowy startu serwera
	deferred = false, -- Workspace.SignalBehavior = Deferred
	peer = nil :: any, -- „komputer” (serwer albo klient), którego kod właśnie działa
	errors = {} :: { string },
	warnings = {} :: { string },
}

type Timer = { at: number, order: number, peer: any, run: () -> () }
local timers: { Timer } = {}
local deferred: { () -> () } = {}
local cancelled: { [thread]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local owners: { [thread]: any } = setmetatable({}, { __mode = "k" }) :: any
local order = 0

function M.reset(useDeferred: boolean)
	M.now, M.deferred, M.peer = 0, useDeferred, nil
	table.clear(M.errors)
	table.clear(M.warnings)
	table.clear(timers)
	table.clear(deferred)
end

function M.report(message: string)
	table.insert(M.errors, `[{string.format("%.2f", M.now)} s, {if M.peer then M.peer.name else "?"}] {message}`)
end

function M.resume(thread: thread, ...)
	if cancelled[thread] or coroutine.status(thread) == "dead" then
		return
	end
	local before = M.peer
	M.peer = owners[thread] or before
	if not (M.peer and M.peer.gone) then
		local ok, message = coroutine.resume(thread, ...)
		if not ok then
			M.report(`{tostring(message)}\n{debug.traceback(thread)}`)
		end
	end
	M.peer = before
end

function M.spawn(peer: any, target: any, ...): thread
	local thread = target
	if type(target) == "function" then
		thread = coroutine.create(target)
		owners[thread] = peer
	elseif type(target) ~= "thread" then
		error("oczekiwano funkcji albo wątku", 3)
	end
	M.resume(thread, ...)
	return thread
end

function M.after(peer: any, seconds: number, run: () -> ())
	order += 1
	table.insert(timers, { at = M.now + seconds, order = order, peer = peer, run = run })
end

function M.deferCall(peer: any, target: any, ...): thread
	local thread = target
	if type(target) == "function" then
		thread = coroutine.create(target)
		owners[thread] = peer
	end
	local args = table.pack(...)
	table.insert(deferred, function()
		M.resume(thread, table.unpack(args, 1, args.n))
	end)
	return thread
end

function M.flush()
	local rounds = 0
	while #deferred > 0 do
		rounds += 1
		if rounds > 80 then
			M.report("Maximum event re-entrancy depth exceeded (zdarzenia odłożone w kółko)")
			table.clear(deferred)
			return
		end
		local batch = deferred
		deferred = {}
		for _, run in batch do
			run()
		end
	end
end

function M.runTimers()
	local due = {}
	for i = #timers, 1, -1 do
		if timers[i].at <= M.now + 1e-9 then
			table.insert(due, table.remove(timers, i) :: Timer)
		end
	end
	table.sort(due, function(a, b)
		return if a.at ~= b.at then a.at < b.at else a.order < b.order
	end)
	for _, timer in due do
		if not (timer.peer and timer.peer.gone) then
			timer.run()
		end
	end
end

function M.pending(peer: any): number
	local n = 0
	for _, timer in timers do
		n += if timer.peer == peer then 1 else 0
	end
	return n
end

M.task = {
	spawn = function(target, ...)
		return M.spawn(M.peer, target, ...)
	end,
	defer = function(target, ...)
		return M.deferCall(M.peer, target, ...)
	end,
	delay = function(seconds: number, target, ...)
		local thread = if type(target) == "function" then coroutine.create(target) else target
		owners[thread] = owners[thread] or M.peer
		local args = table.pack(...)
		M.after(M.peer, seconds or 0, function()
			M.resume(thread, table.unpack(args, 1, args.n))
		end)
		return thread
	end,
	wait = function(seconds: number?)
		if seconds ~= nil and type(seconds) ~= "number" then
			error("task.wait: oczekiwano liczby", 2)
		end
		local thread, start = coroutine.running(), M.now
		M.after(M.peer, seconds or 0, function()
			M.resume(thread)
		end)
		coroutine.yield()
		return M.now - start
	end,
	cancel = function(thread: thread)
		if type(thread) ~= "thread" then
			error("task.cancel: oczekiwano wątku", 2)
		elseif coroutine.status(thread) == "running" or coroutine.status(thread) == "normal" then
			error("task.cancel: cannot cancel thread (właśnie działa)", 2)
		end
		cancelled[thread] = true
	end,
}

return M
