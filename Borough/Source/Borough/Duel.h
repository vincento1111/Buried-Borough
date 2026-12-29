#pragma once

// Timings in seconds. No engine dependencies so these rules can be tested without a viewport.
namespace BoroughDuel
{
enum class Move { Idle, Slash, Bash, Cast, Roll, Quick, Heavy, Stunned, Dead, Shoot, Volley, Frost, Pulse, Pull, Slam, BowDraw, Kindle };
enum class Role { Player, Scavenger, Raider, Archer, Mage };
constexpr bool Ranged(Role R) { return R==Role::Archer || R==Role::Mage; }
struct EnemyStats
{
    float Life, Pursuit, FirstDelay, Recovery, ShotSpeed;
};
// Recovery is the breathing room after the attack animation finishes.
constexpr EnemyStats Stats(Role R)
{
    switch (R)
    {
        case Role::Scavenger: return {170,315,.25f,.19f,0};
        case Role::Raider:    return {126,406,.40f,.38f,0};
        case Role::Archer:    return {88,265,.27f,1.30f,2350};
        case Role::Mage:      return {96,245,1.08f,1.62f,1275};
        default:              return {100,0,0,0,0};
    }
}
constexpr bool Winding(Move M) { return M==Move::Heavy || M==Move::Quick || M==Move::BowDraw || M==Move::Kindle; }
enum class Weapon { Sword, Axe, Hammer, Bow };
enum class Kind { Sword, Axe, Hammer, Bash, Spark, Arrow, Volley, Frost, Pulse, Pull, Slam, Club, Shaft, Ember };
constexpr bool Archer(Move M) { return M==Move::Shoot || M==Move::Volley || M==Move::Frost; }
constexpr bool Spell(Move M) { return M==Move::Cast || M==Move::Pulse || M==Move::Pull; }
constexpr bool Weighty(Weapon W) { return W==Weapon::Hammer || W==Weapon::Axe; }
constexpr Move Basic(Weapon W) { return W==Weapon::Bow ? Move::Shoot : Move::Slash; }
constexpr Move Skill(Weapon W) { return W==Weapon::Bow ? Move::Volley : Weighty(W) ? Move::Slam : Move::Bash; }
constexpr Move Magic(Weapon W) { return W==Weapon::Bow ? Move::Frost : Weighty(W) ? Move::Pull : Move::Pulse; }
constexpr int ManaCost(Move M) { return M==Move::Cast ? 15 : M==Move::Frost ? 18 : Spell(M) ? 22 : 0; }
struct Strike
{
    Kind Type;
    float Power, Stagger, Stop, Flinch;
    float Charge=0;
};
constexpr Strike Attack(Kind K,float Charge=0)
{
    if (Charge>0)
    {
        Strike S=Attack(K);
        S.Power*=1.f+.85f*Charge;
        S.Stagger*=1.f+Charge;
        S.Stop+=.019f*Charge;
        S.Flinch+=.06f*Charge;
        S.Charge=Charge;
        return S;
    }
    switch(K)
    {
        case Kind::Sword: return {K,16,13,.038f,.082f};
        case Kind::Axe: return {K,29,39,.060f,.175f};
        case Kind::Hammer: return {K,34,57,.073f,.23f};
        case Kind::Bash: return {K,9,40,.053f,.18f};
        case Kind::Slam: return {K,37,68,.076f,.25f};
        case Kind::Arrow: return {K,22,10,.024f,.07f};
        case Kind::Volley: return {K,12,6,.025f,.075f};
        case Kind::Frost: return {K,24,18,.036f,.14f};
        case Kind::Pulse: return {K,22,50,.045f,.17f};
        case Kind::Pull: return {K,13,35,.034f,.19f};
        case Kind::Spark: return {K,28,20,.034f,.108f};
        case Kind::Shaft: return {K,13,9,.022f,.045f};
        case Kind::Ember: return {K,18,19,.034f,.072f};
        default: return {K,19,15,.041f,.08f};
    }
}
enum class Stroke { Forehand, Backhand, Thrust, Cleave, Rise, Count };
struct Timing { float Windup, Total, Cost; };

constexpr Timing GetTiming(Move M, Stroke Blade = Stroke::Forehand)
{
    switch (M)
    {
        case Move::Slash:
            switch (Blade)
            {
                case Stroke::Backhand: return {.136f,.370f,5};
                case Stroke::Thrust: return {.125f,.350f,4};
                case Stroke::Cleave: return {.190f,.465f,6};
                case Stroke::Rise: return {.155f,.405f,5};
                default: return {.145f,.385f,5};
            }
        case Move::Bash: return {.12f,.50f,8};
        case Move::Slam: return {.32f,.78f,14};
        case Move::Shoot: return {.405f,.69f,5};
        case Move::Volley: return {.48f,.87f,11};
        case Move::Frost: return {.46f,.81f,4};
        case Move::Pulse: return {.225f,.60f,0};
        case Move::Pull: return {.19f,.56f,0};
        case Move::Roll: return {0,.40f,8};
        case Move::Cast: return {.16f,.41f,0};
        case Move::Quick: return {.36f,.87f,0};
        case Move::Heavy: return {.73f,1.42f,0};
        case Move::BowDraw: return {.69f,1.10f,0};
        case Move::Kindle: return {.94f,1.51f,0};
        case Move::Stunned: return {0,.62f,0};
        default: return {0,0,0};
    }
}

constexpr float Min(float A,float B) { return A < B ? A : B; }
constexpr float Max(float A,float B) { return A > B ? A : B; }

struct StrikeStep
{
    float Baked, Distance, Push, Settle, Plant, Gather;
    static constexpr float Smooth(float Phase,float Start,float End)
    {
        const float X = Min(1,Max(0,(Phase-Start)/(End-Start)));
        return X*X*(3-2*X);
    }
    constexpr float At(float Phase) const { return Distance*Smooth(Phase,Push,Settle); }
    // The clips already contain the shorter stride. Move each foot through
    // only the extra distance, subtracting the capsule motion in mesh space.
    constexpr float AnkleOffset(float Phase, bool Lead) const
    {
        const float Foot = Lead ? Smooth(Phase,Push-.08f,Plant)
                                : Smooth(Phase,Push+Gather*.75f,Settle+Gather);
        return (Distance-Baked)*(Foot-Smooth(Phase,Push,Settle));
    }
};
inline constexpr StrikeStep Steps[] = {
#define BOROUGH_STEP(Clip, Baked, Distance, Push, Settle, Plant, Gather) \
    {Baked, Distance, Push/1000.f, Settle/1000.f, Plant/1000.f, Gather/1000.f},
#include "StrikeSteps.inl"
#undef BOROUGH_STEP
};
static_assert(sizeof(Steps)/sizeof(StrikeStep)==int(Stroke::Count)+1);

// Cubic Hermite segment with endpoint slopes measured in clip phase per
// unit of recovery. The blade decelerates past contact, never fully freezes.
constexpr float Ease(float X, float A, float B, float Start, float End, float In, float Out)
{
    const float U=(X-A)/(B-A);
    return Start+(End-Start)*U*U*(3-2*U)+(B-A)*U*(1-U)*((1-U)*In-U*Out);
}

constexpr float SwordPhase(float Age, Timing T)
{
    if (Age<T.Windup)
    {
        const float Load=Age/T.Windup;
        return .46f*Load*(.78f+.22f*Load*Load);
    }
    const float Recovery=T.Total-T.Windup;
    const float X=Min(1,(Age-T.Windup)/Recovery);
    if (X<.20f) return Ease(X,0,.2f,.46f,.59f,.46f*1.44f*Recovery/T.Windup,.28f);
    if (X<.43f) return Ease(X,.2f,.43f,.59f,.642f,.28f,.33f);
    return Ease(X,.43f,1,.642f,1,.33f,.78f);
}

struct Fighter
{
    Role Duty=Role::Player;
    Weapon Equipped=Weapon::Sword;
    int Toughness=10, Armor=2;
    float Stop=0, Flinch=0, Chill=0, BleedTick=0, SpecialCD=0, MagicCD=0;
    int BleedStacks=0, TicksLeft=0;
    bool Split=false;
    constexpr int Strength() const { return Strong ? 15 : 10; }
    constexpr bool CanSever(int Force, Kind K, Stroke Cut) const
    {
        return Force*2>=Toughness*3 && Force>Toughness+Armor &&
            (K==Kind::Sword || K==Kind::Axe) && (Cut==Stroke::Forehand || Cut==Stroke::Backhand);
    }
    constexpr Timing CostOf(Move M, Stroke Cut) const
    {
        const auto T=GetTiming(M,Cut);
        if (M==Move::Stunned && Duty!=Role::Player) return {0,.48f,0};
        if (M!=Move::Slash || !Weighty(Equipped)) return T;
        const float Mass = Equipped==Weapon::Hammer ? 1.68f : 1.37f;
        return {T.Windup*Mass,T.Total*Mass,T.Cost+ (Equipped==Weapon::Hammer ? 4 : 2)};
    }
    static constexpr float SprintCost = 2.f;
    static constexpr float RestRecovery = 8.f;
    static constexpr float JogRecovery = 5.f;
    static constexpr float JumpCost = 4.f;
    int Agility = 10;
    constexpr float SpeedScale() const { return Min(1.35f,Max(.8f,1.f+(Agility-10)*.02f)); }
    constexpr float TravelSpeed(bool Walking, bool Running) const
    {
        return (Walking ? 175.f : Running ? 640.f : 385.f)*SpeedScale();
    }
    Move Action = Move::Idle;
    Stroke Blade = Stroke::Forehand, NextBlade = Stroke::Forehand;
    float Age = 0, Life = 100, Energy = 100, Capacity = 100, Mana = 60;
    float PoiseDamage = 0, PoiseTimer = 0;
    bool Spent=false, Released=false;
    float Hold=0, Power=0;
    bool Guard = false, Strong = false, Winded = false;

    constexpr Timing CurrentTiming() const { return CostOf(Action,Blade); }
    constexpr const StrikeStep* Footwork() const
    {
        if (Action==Move::Slash || Action==Move::Slam) return &Steps[int(Blade)];
        if (Action==Move::Bash) return &Steps[int(Stroke::Count)];
        return nullptr;
    }
    constexpr float StepAt(float Phase) const { return Footwork() ? Footwork()->At(Phase) : 0.f; }
    constexpr bool CanStride() const
    {
        return Action==Move::Idle || Spell(Action) || Archer(Action) || Action==Move::Slash || Action==Move::Bash || Action==Move::Slam;
    }
    constexpr float Phase() const
    {
        const Timing T = CurrentTiming();
        if (T.Total<=0) return 0;
        if (Action==Move::Slash || Action==Move::Slam) return SwordPhase(Age,T);
        if (!Spell(Action) && !Archer(Action) && Action!=Move::Bash) return Min(1,Age/T.Total);
        const float Frame = Archer(Action) ? .60f : Action==Move::Bash ? .38f : .46f;
        return Age < T.Windup ? Frame*Age/T.Windup :
            Min(1,Frame+(1-Frame)*(Age-T.Windup)/(T.Total-T.Windup));
    }
    constexpr float ActionPace() const
    {
        // Ease into the plant and let the next step start during recovery.
        const float Floor = Spell(Action) ? .61f : Archer(Action) ? .65f : Action==Move::Bash ? .36f : Action==Move::Slam ? .28f :
            Action==Move::Slash ? (Blade==Stroke::Cleave ? .38f : .48f) : 1.f;
        const float T = Phase();
        const float X = Min(1.f,Min(T/.22f,(1-T)/.31f));
        return 1-(1-Floor)*X*X*(3-2*X);
    }
    constexpr void Enter(Move Next)
    {
        Guard = false;
        Hold=Power=0;
        Released=false;
        Action = Next;
        Age = 0;
    }
    constexpr bool Spend(float Amount)
    {
        if (Energy < Amount) return false;
        Energy -= Amount;
        if (Amount > 0) Spent=true;
        return true;
    }
    // Called after this frame's inputs. A sprint drains continuously, while
    // discrete actions and blocks only spend on their payment frame.
    constexpr void Recover(float Dt, bool Jogging)
    {
        if (!Spent && Action!=Move::Dead)
            Energy=Min(Capacity,Energy+Dt*(Jogging ? JogRecovery : RestRecovery));
        if (Energy>=15) Winded=false;
        Spent=false;
    }
    static constexpr float TapWindow=.145f, FullDraw=.62f;
    constexpr bool Chargeable() const
    {
        return Action==Move::Slash || Action==Move::Shoot || Action==Move::Frost || Spell(Action);
    }
    constexpr float Load() const
    {
        return Min(1.f,Max(0.f,(Hold-TapWindow)/(FullDraw-TapWindow)));
    }
    // A held cut can pass the usual sound marker during the windup.
    // In that case the release itself starts the weapon's passing sound.
    constexpr bool StartsSwing(float PreviousAge,bool WasReleased) const
    {
        if (Action!=Move::Slam && (Action!=Move::Slash || !Released)) return false;
        const float Windup=CurrentTiming().Windup;
        const float At=Max(Windup*.46f,Windup-(Weighty(Equipped)?.117f:.077f));
        return Age>=At && (PreviousAge<At || (Action==Move::Slash && !WasReleased));
    }
    constexpr bool UsesMana() const { return Action==Move::Frost || Spell(Action); }
    constexpr float Surcharge() const
    {
        return UsesMana() ? (Action==Move::Cast ? 7.f:9.f) : (Weighty(Equipped) ? 5.f:3.f);
    }
    // Animate the initial windup immediately. Only slow the loaded portion,
    // before the weapon enters the contact window. Release early for a tap.
    constexpr float AttackTime(float Dt, bool Held)
    {
        if (Released || !Chargeable()) return Dt;
        const float Windup=CurrentTiming().Windup;
        const float Start=Min(.10f,Windup*.53f);
        const float End=Windup*(Action==Move::Slash ? .65f : .91f);
        const float Used=Held ? Min(Dt,FullDraw-Hold) : 0;
        Hold+=Used;
        if (Held && Hold<FullDraw)
            return Max(0.f,Min(Hold,Start)+(End-Start)*Load()-Age);
        Released=true;
        const float Available=UsesMana()?Mana:Energy;
        Power=Min(Load(),Available/Surcharge());
        const float Pay=Min(Available,Surcharge()*Power);
        if (UsesMana()) Mana-=Pay;
        else Spend(Pay);
        // Brief taps recover their original timing without skipping contact.
        const float Resume=Power>0 ? Start+(End-Start)*Load() : Min(Hold,Windup*.76f);
        return Max(0.f,Resume-Age)+Dt-Used;
    }
    constexpr bool Sprint(float Dt)
    {
        // Avoid alternating between a few sprint frames and a jog at exhaustion.
        if (Winded || Guard || Action != Move::Idle) return false;
        if (Energy <= 0) { Winded = true; return false; }
        Spend(Min(Energy,SprintCost*Dt));
        if (Energy <= 0) Winded = true;
        return true;
    }
    constexpr bool Begin(Move Next)
    {
        if (Action != Move::Idle || Mana < ManaCost(Next) || Flinch>0 || Stop>0) return false;
        if ((Next==Move::Volley || Next==Move::Slam) && SpecialCD>0) return false;
        if (Next==Magic(Equipped) && MagicCD>0) return false;
        if (!Spend(CostOf(Next,NextBlade).Cost)) return false;
        if (Next==Move::Slam || Next==Move::Volley) SpecialCD=2.2f;
        if (Next==Magic(Equipped)) MagicCD=3.5f;
        if (Next==Move::Slam) Blade=Stroke::Cleave;
        if (Next==Move::Slash)
        {
            Blade=NextBlade;
            NextBlade=Stroke((int(Blade)+1)%int(Stroke::Count));
            if (Weighty(Equipped) && NextBlade==Stroke::Thrust) NextBlade=Stroke::Cleave;
        }
        Mana -= ManaCost(Next);
        Enter(Next);
        return true;
    }
    // Spend only the frozen portion of a frame, so the pause remains short at 30 Hz.
    constexpr float ActiveTime(float Dt)
    {
        float Held=Min(Dt,Stop);
        Stop-=Held;
        Dt-=Held;
        Held=Min(Dt,Flinch);
        Flinch-=Held;
        return Dt-Held;
    }
    constexpr void Effects(float Dt)
    {
        SpecialCD=Max(0,SpecialCD-Dt);
        MagicCD=Max(0,MagicCD-Dt);
        Chill=Max(0,Chill-Dt);
        if (TicksLeft<=0 || Action==Move::Dead) return;
        BleedTick-=Dt;
        while (BleedTick<=0 && TicksLeft>0)
        {
            Life=Max(0,Life-2.f*BleedStacks);
            --TicksLeft;
            BleedTick+=.7f;
            if (!TicksLeft || Life<=0) TicksLeft=BleedStacks=0;
            if (Life<=0) Enter(Move::Dead);
        }
    }
    // Returns a single contact event even when a frame spans the whole attack.
    constexpr Move Advance(float Dt, bool Held = false)
    {
        // The procedural scavenger uses the elapsed death time for its fall.
        // Keep advancing the clock without re-entering the action machine.
        if (Action == Move::Dead) { Age+=Dt; return Move::Idle; }
        PoiseTimer -= Dt;
        if (PoiseTimer <= 0) PoiseDamage = 0;
        Mana = Min(60, Mana + 2.5f*Dt);
        Dt=AttackTime(Dt,Held);
        const Timing T = CurrentTiming();
        const Move Contact = Age < T.Windup && Age + Dt >= T.Windup ? Action : Move::Idle;
        Age += Dt;
        if (T.Total > 0 && Age >= T.Total) Enter(Move::Idle);
        return Contact;
    }
    constexpr bool Hit(float Damage, float Stagger, bool Frontal)
    {
        if (Action == Move::Dead || (Action == Move::Roll && Age >= .035f && Age < .275f))
            return false;
        if (Frontal && Guard)
        {
            if (Spend(Damage * .5f)) return true;
            Spent=true;
            Winded = true;
            Energy = 0;
            Stagger = 50;
        }
        Life = Max(0, Life - Damage);
        PoiseDamage += Stagger;
        PoiseTimer = 2;
        if (Life <= 0) Enter(Move::Dead);
        else if (PoiseDamage >= 50)
        {
            Enter(Move::Stunned);
            PoiseDamage = 0;
        }
        return true;
    }
    constexpr float BashPower() const { return Strong ? 60.f : 40.f; }
    constexpr bool Receive(Strike Blow, int Force, Stroke Cut, bool Frontal)
    {
        const bool Edge=Blow.Type==Kind::Sword || Blow.Type==Kind::Axe;
        const bool Steel=Edge || Blow.Type==Kind::Hammer || Blow.Type==Kind::Slam;
        const float Damage=Max(1,Blow.Power+(Steel ? Force-10 : 0)-
            (Steel || Blow.Type==Kind::Arrow || Blow.Type==Kind::Volley ? Max(0,float(Armor-2)) : 0));
        const bool Finish=CanSever(Force,Blow.Type,Cut) && Life<=Damage*2;
        const float Before=Life;
        if (!Hit(Finish ? Life : Damage,Blow.Stagger,Frontal)) return false;
        Stop=Max(Stop,Blow.Stop);
        if (Life==Before) return true;
        if (Life<=0) { Split=Finish; TicksLeft=BleedStacks=0; Flinch=0; return true; }
        if (Blow.Type==Kind::Sword)
        {
            if (!TicksLeft) BleedTick=.7f;
            TicksLeft=3;
            if (BleedStacks<3) ++BleedStacks;
        }
        if (Blow.Type==Kind::Frost) Chill=2.7f+1.6f*Blow.Charge;
        // A light blow delays an attack. Only a poise break cancels it.
        if (Action!=Move::Stunned) Flinch=Max(Flinch,Blow.Flinch*(Duty==Role::Player ? 1.f:.76f));
        else Flinch=0;
        return true;
    }
};
}
