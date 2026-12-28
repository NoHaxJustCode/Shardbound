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

FKey UShardboundKeyBindings::KeyFor(FName Action) const
{
	for (const FShardboundKeyBinding& Binding : Overrides)
	{
		if (Binding.Action == Action && Binding.Key.IsValid())
		{
			return Binding.Key;
		}
	}
	for (const FShardboundKeyBinding& Binding : Defaults())
	{
		if (Binding.Action == Action)
		{
			return Binding.Key;
		}
	}
	return EKeys::Invalid;
}

bool UShardboundKeyBindings::Rebind(FName Action, FKey Key)
{
	const FKey Old = KeyFor(Action);
	if (!Old.IsValid() || !Key.IsValid())
	{
		return false;
	}
	for (const FShardboundKeyBinding& Binding : Defaults())
	{
		if (Binding.Action != Action && KeyFor(Binding.Action) == Key)
		{
			Set(Binding.Action, Old);
		}
	}
	Set(Action, Key);
	SaveConfig();
	return true;
}

void UShardboundKeyBindings::Set(FName Action, FKey Key)
{
	for (FShardboundKeyBinding& Binding : Overrides)
	{
		if (Binding.Action == Action)
		{
			Binding.Key = Key;
			return;
		}
	}
	Overrides.Add({ Action, Key });
}
