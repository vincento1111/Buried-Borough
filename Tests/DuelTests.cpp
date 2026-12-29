#include "../Borough/Source/Borough/Duel.h"
#include <initializer_list>
using namespace BoroughDuel;

constexpr bool Interrupts()
{
    Fighter Player, Enemy;
    Enemy.Begin(Move::Heavy);
    Enemy.Hit(6,Player.BashPower(),true);
    if (Enemy.Action != Move::Heavy) return false;
    Enemy.Hit(20,15,true);
    if (Enemy.Action != Move::Stunned || Enemy.Advance(1) != Move::Idle) return false;
    Player.Strong = true;
    Enemy.Begin(Move::Heavy);
    Enemy.Hit(6,Player.BashPower(),true);
    return Enemy.Action == Move::Stunned;
}
constexpr bool Defence()
{
    Fighter F;
    F.Guard = true;
    F.Hit(20,10,true);
    if (F.Life != 100 || F.Energy != 90) return false;
    F.Hit(20,10,false);
    if (F.Life != 80) return false;
    F.Begin(Move::Roll);
    F.Advance(.1f);
    if (F.Hit(20,10,true)) return false;
    F.Advance(.2f);
    return F.Hit(20,10,true) && F.Life == 60;
}
constexpr bool TimingCheck()
{
    Fighter F;
    F.Begin(Move::Slash);
    if (F.Advance(.1f) != Move::Idle || F.Advance(.1f) != Move::Slash) return false;
    if (F.Advance(.5f) != Move::Idle || F.Energy != 95) return false;
    F.Begin(Move::Cast);
    if (F.Mana != 45 || F.Advance(.8f) != Move::Cast) return false;
    F.Mana = 12;
    F.Energy = 1;
    if (F.Begin(Move::Cast) || F.Begin(Move::Roll)) return false;
    F.Hit(100,50,false);
    return !F.Begin(Move::Quick) && F.Action == Move::Dead;
}
static_assert(Interrupts());
static_assert(Defence());
static_assert(TimingCheck());
constexpr bool ImpactRules()
{
    Fighter Target;
    Target.Begin(Move::Heavy);
    Target.Receive(Attack(Kind::Sword),10,Stroke::Forehand,true);
    if (Target.Life!=84 || Target.BleedStacks!=1 || Target.ActiveTime(.06f)!=0) return false;
    if (Target.Action!=Move::Heavy || Target.ActiveTime(.10f)<.039f) return false;
    Target.Effects(2.2f);
    if (Target.Life!=78 || Target.BleedStacks) return false;
    Target.Receive(Attack(Kind::Hammer),18,Stroke::Backhand,true);
    if (Target.Action!=Move::Stunned || Target.Split) return false;
    Fighter Guard;
    Guard.Guard=true;
    Guard.Receive(Attack(Kind::Sword),15,Stroke::Forehand,true);
    if (Guard.Life!=100 || Guard.BleedStacks) return false;
    for (int I=0;I<6;++I)
    {
        Fighter F;
        if (I==1) F.Armor=8;
        if (I==2) F.Toughness=11;
        F.Life=12;
        F.Receive(Attack(I==3 ? Kind::Arrow:Kind::Axe),I==4?14:15,I==5?Stroke::Thrust:Stroke::Forehand,true);
        if (F.Split!=(I==0)) return false;
        if (F.Advance(.52f)!=Move::Idle || F.Action!=Move::Dead || F.Age<.5f) return false;
    }
    Fighter Bow;
    Bow.Equipped=Weapon::Bow;
    if (!Bow.Begin(Magic(Bow.Equipped)) || Bow.Mana!=42) return false;
    if (Bow.Advance(.52f)!=Move::Frost || Bow.Advance(1)!=Move::Idle) return false;
    if (Bow.Begin(Move::Frost)) return false;
    Bow.Effects(4.f);
    return Bow.Begin(Move::Frost);
}
static_assert(ImpactRules());
static_assert(Stats(Role::Raider).Pursuit>Fighter{}.TravelSpeed(false,false));
static_assert(Stats(Role::Raider).Pursuit<Fighter{}.TravelSpeed(false,true));
static_assert(Stats(Role::Archer).Life>2*Attack(Kind::Arrow,1).Power);
static_assert(Stats(Role::Mage).Life>Attack(Kind::Spark,1).Power+Attack(Kind::Spark).Power);
static_assert(GetTiming(Move::Heavy).Windup>GetTiming(Move::Slash).Total+GetTiming(Move::Bash).Windup);
static_assert(GetTiming(Move::BowDraw).Total+Stats(Role::Archer).Recovery<2.5f);

constexpr bool ExtendedStrides()
{
    constexpr float Previous[]={82,66,116,90,72,55};
    static_assert(sizeof(Previous)/sizeof(*Previous)==sizeof(Steps)/sizeof(*Steps));
    int Index=0;
    for (const StrikeStep& Step:Steps)
    {
        const float Travel=Previous[Index++]*1.2f;
        if (Step.Distance<Travel-.001f || Step.Distance>Travel+.001f) return false;
        if (Step.AnkleOffset(0,true)!=0 || Step.AnkleOffset(0,false)!=0 ||
            Step.AnkleOffset(1,true)!=0 || Step.AnkleOffset(1,false)!=0) return false;
        // Once the lead boot lands, the forward motion of the body and
        // backwards motion of the ankle must cancel in world coordinates.
        for (int Frame=0;Frame<=20;++Frame)
        {
            const float T=Step.Plant+(1-Step.Plant)*Frame/20.f;
            const float BakedFoot=Step.Baked*(1-Step.Smooth(T,Step.Push,Step.Settle));
            const float Position=Step.At(T)+BakedFoot+Step.AnkleOffset(T,true);
            if (Position<Step.Distance-.001f || Position>Step.Distance+.001f) return false;
        }
    }
    return true;
}
static_assert(ExtendedStrides());

int main()
{
    constexpr int Frames[] = {30, 60, 120, 144, 240};
    for (int Fps : Frames)
    {
        Fighter Hero, Enemy;
        const float Frame = 1.f/Fps;
        for (Weapon W:{Weapon::Sword,Weapon::Axe,Weapon::Hammer})
        for (Move M:{Move::Slash,Skill(W)})
        for (float Hold:{.06f,.34f,.78f})
        {
            Fighter F;
            F.Equipped=W;
            if (!F.Begin(M) || !F.Footwork()) return 54;
            const auto& Step=*F.Footwork();
            float Total=0;
            int Contacts=0;
            for (int I=0;I<Fps*2 && F.Action==M;++I)
            {
                const float Was=F.StepAt(F.Phase());
                const Move Hit=F.Advance(Frame,I*Frame<Hold);
                const float Now=F.Action==M ? F.StepAt(F.Phase()) : Step.Distance;
                if (Now<Was || Now>Step.Distance) return 55;
                Total+=Now-Was;
                if (Hit==M)
                {
                    if (Total<Step.Distance*.70f) return 56;
                    ++Contacts;
                }
            }
            if (Contacts!=1 || Total<Step.Distance-.001f || Total>Step.Distance+.001f) return 57;
        }
        for (auto M : {Move::Heavy,Move::Quick,Move::BowDraw,Move::Kindle})
        {
            Fighter Attacker;
            Attacker.Duty=Role::Scavenger;
            Attacker.Begin(M);
            int Contacts=0;
            for (int I=0;I<Fps*2;++I)
                if (Attacker.Advance(Frame)==M)
                {
                    if (Attacker.Age<GetTiming(M).Windup || Attacker.Age>GetTiming(M).Windup+Frame+.0001f) return 34;
                    ++Contacts;
                }
            if (Contacts!=1 || Attacker.Action!=Move::Idle) return 35;
            Attacker.Receive(Attack(Kind::Hammer),10,Stroke::Cleave,true);
            if (Attacker.Action!=Move::Stunned || Attacker.CurrentTiming().Total>=.5f) return 36;
        }
        for (auto K : {Kind::Axe,Kind::Hammer,Kind::Sword,Kind::Arrow})
        {
            Fighter Target;
            Target.Begin(Move::Heavy);
            const auto Strike=Attack(K);
            Target.Receive(Strike,10,Stroke::Backhand,true);
            float Active=0;
            for (int I=0;I<Fps;++I)
            {
                Target.Effects(Frame);
                Active+=Target.ActiveTime(Frame);
            }
            const float Lost=Strike.Stop+(K==Kind::Hammer ? 0.f:Strike.Flinch);
            if (Active+Lost>1.0001f || Active+Lost<.9999f) return 26;
            if ((K==Kind::Sword)!=(Target.BleedStacks>0)) return 27;
        }
        Fighter Runner;
        if (Runner.TravelSpeed(false,false)!=385 || Runner.TravelSpeed(false,true)!=640) return 4;
        Runner.Agility += 5;
        if (Runner.TravelSpeed(false,false)<423 || Runner.TravelSpeed(false,true)<703) return 5;
        for (int I=0; I<50*Fps; ++I)
        {
            Runner.Advance(Frame);
            if (!Runner.Sprint(Frame)) return 6;
            Runner.Recover(Frame,true);
        }
        if (Runner.Energy>.02f) return 7;
        if (Runner.Energy>0) { Runner.Sprint(Frame); Runner.Recover(Frame,true); }
        if (!Runner.Winded || Runner.Energy>0) return 7;
        Runner.Recover(Frame,false);
        if (Runner.Energy!=8.f*Frame) return 9;
        for (int I=1; I<Fps; ++I)
        {
            Runner.Advance(Frame);
            if (Runner.Sprint(Frame)) return 8;
            Runner.Recover(Frame,false);
        }
        if (Runner.Energy<7.99f || Runner.Energy>8.01f) return 9;
        Fighter Jogger = Runner;
        for (int I=0; I<6*Fps; ++I)
        {
            Runner.Recover(Frame,false);
            Jogger.Recover(Frame,true);
        }
        if (Runner.Energy<55.9f || Runner.Energy>56.1f || Runner.Winded || Jogger.Energy>=Runner.Energy) return 10;
        for (int I=0; I<7*Fps; ++I) Runner.Recover(Frame,false);
        if (Runner.Energy!=100) return 11;
        for (auto M : {Move::Slash,Move::Shoot,Move::Cast,Move::Frost,Move::Pull,Move::Pulse})
        {
            for (float Held:{.08f,.38f,1.3f})
            {
                Fighter F;
                if (!F.Begin(M)) return 28;
                const float Expected=F.Energy;
                int Hits=0;
                for(int I=0;I<Fps*2;++I)
                {
                    if (F.Advance(Frame,I*Frame<Held)==M)
                    {
                        ++Hits;
                        if ((Held<.1f && F.Power!=0) || (Held>.9f && F.Power<.999f)
                            || (Held==.38f && (F.Power<.45f || F.Power>.58f))) return 29;
                        if (F.UsesMana() ? F.Mana<0 : F.Energy!=Expected-F.Power*F.Surcharge()) return 30;
                    }
                }
                if (Hits!=1) return 31;
            }
        }
        for (auto W:{Weapon::Sword,Weapon::Axe,Weapon::Hammer})
        for (auto M:{Move::Slash,Move::Slam})
        for (float Held:{0.f,.11f,.38f,1.3f})
        {
            if (M==Move::Slam && !Weighty(W)) continue;
            Fighter F;
            F.Equipped=W;
            if (!F.Begin(M)) return 50;
            int Swings=0, Hits=0;
            for (int I=0;I<Fps*2;++I)
            {
                const float Previous=F.Age;
                const bool Released=F.Released;
                const Move Contact=F.Advance(Frame,I*Frame<Held);
                if (F.StartsSwing(Previous,Released))
                {
                    if (M==Move::Slash && !F.Released) return 51;
                    ++Swings;
                }
                if (Contact==M && (++Hits!=1 || Swings!=1)) return 52;
            }
            if (Swings!=1 || Hits!=1) return 53;
        }
        Fighter Interrupted;
        Interrupted.Begin(Move::Slash);
        Interrupted.Advance(.42f,true);
        Interrupted.Hit(10,55,false);
        if (Interrupted.Energy!=95 || Interrupted.Load()!=0 || Interrupted.Action!=Move::Stunned) return 32;
        Interrupted.Guard=true;
        Interrupted.Recover(Frame,false);
        Interrupted.Recover(Frame,false);
        if (Interrupted.Energy<=95) return 33;
        Fighter Combo;
        for (int I=0;I<5;++I)
        {
            if (!Combo.Begin(Move::Slash) || int(Combo.Blade)!=I || !Combo.CanStride()) return 12;
            const auto Strike=Combo.CurrentTiming();
            if (SwordPhase(Strike.Windup,Strike)!=.46f) return 22;
            if (SwordPhase(Strike.Windup*.5f,Strike)>.21f) return 23;
            if (SwordPhase(Strike.Windup+.074f,Strike)>.65f) return 24;
            int Hits=0;
            float Travel=0;
            float Phase=0;
            while (Combo.Action!=Move::Idle)
            {
                if (Combo.Phase()<Phase || Combo.Phase()>1.001f) return 25;
                Phase=Combo.Phase();
                if (Combo.ActionPace()<.379f || Combo.ActionPace()>1.001f) return 13;
                const float Step=Combo.StepAt(Combo.Phase());
                if (Step<Travel || Step>Steps[I].Distance) return 19;
                Travel=Step;
                if (Combo.Advance(Frame)==Move::Slash) ++Hits;
            }
            if (Hits!=1) return 14;
            if (Travel!=Steps[I].Distance || Steps[I].At(.46f)<Travel*.6f) return 20;
        }
        if (Combo.NextBlade!=Stroke::Forehand || Combo.Energy!=75) return 15;
        Combo.Energy=1;
        if (Combo.Begin(Move::Slash) || Combo.NextBlade!=Stroke::Forehand) return 16;
        if (!Combo.Begin(Move::Cast) || !Combo.CanStride()) return 17;
        if (Combo.StepAt(.5f)!=0) return 21;
        if (Combo.Advance(.16f)!=Move::Cast || Combo.ActionPace()<.60f || Combo.ActionPace()>.62f) return 18;
        Enemy.Begin(Move::Heavy);
        Hero.Begin(Move::Slash);
        int Contacts = 0;
        for (int I=0; I<2*Fps; ++I)
        {
            const Move Event = Hero.Advance(Frame);
            if (Event == Move::Slash) { Enemy.Hit(24,15,true); ++Contacts; }
            if (Event == Move::Bash) { Enemy.Hit(9,Hero.BashPower(),true); ++Contacts; }
            if (Hero.Action == Move::Idle && Contacts == 1) Hero.Begin(Move::Bash);
            if (Enemy.Advance(Frame) == Move::Heavy) return 1;
        }
        if (Contacts != 2 || Enemy.Life != 67 || Hero.Action != Move::Idle) return 2;
        Enemy.Advance(2);
        if (Enemy.PoiseDamage != 0) return 3;
    }
    return 0;
}
