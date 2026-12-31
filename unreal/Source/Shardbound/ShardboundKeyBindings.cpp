#include "ShardboundKeyBindings.h"

const TArray<FShardboundKeyBinding>& UShardboundKeyBindings::Defaults()
{
	static const TArray<FShardboundKeyBinding> Table = {
		{ TEXT("MoveForward"), EKeys::W },
		{ TEXT("MoveBack"), EKeys::S },
		{ TEXT("MoveLeft"), EKeys::A },
		{ TEXT("MoveRight"), EKeys::D },
		{ TEXT("Attack"), EKeys::LeftMouseButton },
		{ TEXT("Ability1"), EKeys::Q },
		{ TEXT("Ability2"), EKeys::E },
		{ TEXT("Ability3"), EKeys::R },
		{ TEXT("Ability4"), EKeys::F },
		{ TEXT("Dodge"), EKeys::SpaceBar },
	};
	return Table;
}

namespace
{
	FShardboundKeyBinding* FindAction(TArray<FShardboundKeyBinding>& Bindings, FName Action)
	{
		return Bindings.FindByPredicate([Action](const FShardboundKeyBinding& Entry) { return Entry.Action == Action; });
	}

	// Swap on conflict, preserving the invariant that each action has exactly one distinct key.
	bool ApplyBinding(TArray<FShardboundKeyBinding>& Bindings, FName Action, FKey Key)
	{
		FShardboundKeyBinding* Wanted = FindAction(Bindings, Action);
		if (!Wanted)
		{
			return false;
		}
		FShardboundKeyBinding* Owner = Bindings.FindByPredicate([Key](const FShardboundKeyBinding& Entry) { return Entry.Key == Key; });
		if (Owner && Owner != Wanted)
		{
			Owner->Key = Wanted->Key;
		}
		Wanted->Key = Key;
		return true;
	}
}

bool UShardboundKeyBindings::IsAssignableKey(FKey Key)
{
	return Key.IsValid() && Key.IsBindableToActions() && Key.IsDigital() && !Key.IsButtonAxis()
		&& !Key.IsTouch() && !Key.IsGesture() && !Key.IsVirtual() && !Key.IsDeprecated()
		&& Key != EKeys::AnyKey && Key != EKeys::Escape && Key != EKeys::Tab && Key != EKeys::I
		&& Key != EKeys::One && Key != EKeys::Two && Key != EKeys::Three && Key != EKeys::Four && Key != EKeys::Five;
}

TArray<FShardboundKeyBinding> UShardboundKeyBindings::Resolve(const TArray<FShardboundKeyBinding>& Saved)
{
	TArray<FShardboundKeyBinding> Result = Defaults();
	TSet<FName> SeenActions;
	TSet<FKey> SeenKeys;
	for (const FShardboundKeyBinding& Entry : Saved)
	{
		// Keep the first valid assignment in malformed config, not duplicate or reserved keys.
		if (IsAssignableKey(Entry.Key) && !SeenActions.Contains(Entry.Action) && !SeenKeys.Contains(Entry.Key)
			&& ApplyBinding(Result, Entry.Action, Entry.Key))
		{
			SeenActions.Add(Entry.Action);
			SeenKeys.Add(Entry.Key);
		}
	}
	return Result;
}

FKey UShardboundKeyBindings::KeyFor(FName Action) const
{
	TArray<FShardboundKeyBinding> Bindings = Resolve(Overrides);
	if (const FShardboundKeyBinding* Binding = FindAction(Bindings, Action))
	{
		return Binding->Key;
	}
	return EKeys::Invalid;
}

bool UShardboundKeyBindings::Rebind(FName Action, FKey Key, bool bPersist)
{
	if (!IsAssignableKey(Key))
	{
		return false;
	}
	TArray<FShardboundKeyBinding> Bindings = Resolve(Overrides);
	if (!ApplyBinding(Bindings, Action, Key))
	{
		return false;
	}
	// Rebuild the saved overrides from the effective mapping, also dropping any stale entries.
	Overrides.Reset();
	for (int32 I = 0; I < Bindings.Num(); ++I)
	{
		if (Bindings[I].Key != Defaults()[I].Key)
		{
			Overrides.Add(Bindings[I]);
		}
	}
	if (bPersist)
	{
		SaveConfig();
	}
	return true;
}
