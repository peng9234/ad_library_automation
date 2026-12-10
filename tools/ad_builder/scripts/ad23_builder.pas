{ Run against the two job-local library paths supplied by Python. }
var
    BuildFailed : Boolean;
    BuildStep, BuildDetail : String;
    SchDoc, PcbDoc : IServerDocument;

function RequireBuild(Condition : Boolean; Reason : String) : Boolean;
begin
    if (not Condition) and (not BuildFailed) then
    begin
        BuildFailed := True;
        BuildDetail := Reason;
    end;
    Result := not BuildFailed;
end;

function WireDecode(S : String) : String;
var
    P, Code : Integer;
begin
    Result := '';
    P := Pos('%', S);
    while P > 0 do
    begin
        if not RequireBuild(P + 4 <= Length(S), 'Incomplete percent escape') then Exit;
        Code := StrToInt('$' + Copy(S, P + 1, 4));
        if not RequireBuild(((Code >= 0) and (Code < 32)) or (Code = 37) or (Code = 124),
                            'Only ASCII controls and delimiters can be escaped') then Exit;
        Result := Result + Copy(S, 1, P - 1) + Chr(Code);
        Delete(S, 1, P + 4);
        P := Pos('%', S);
    end;
    Result := Result + S;
end;

function WireEncode(S : String) : String;
var
    I, Code : Integer;
begin
    Result := '';
    for I := 1 to Length(S) do
    begin
        Code := Ord(S[I]);
        if (Code < 32) or (Code > 126) or (S[I] = '%') or (S[I] = '|') then
            Result := Result + '%' + IntToHex(Code, 4)
        else
            Result := Result + S[I];
    end;
end;

procedure SplitRecord(Line : String; Fields : TStringList);
var
    P : Integer;
    Value : String;
begin
    Fields.Clear;
    P := Pos('|', Line);
    while P > 0 do
    begin
        Value := WireDecode(Copy(Line, 1, P - 1));
        if BuildFailed then Exit;
        Fields.Add(Value);
        Delete(Line, 1, P);
        P := Pos('|', Line);
    end;
    Value := WireDecode(Line);
    if not BuildFailed then Fields.Add(Value);
end;

function RequireFields(Fields : TStringList; Count : Integer) : Boolean;
begin
    Result := False;
    if not RequireBuild(Fields.Count > 0, 'Empty job record') then Exit;
    Result := RequireBuild(Fields.Count = Count, 'Invalid field count for ' + Fields[0]);
end;

function FindRecord(Job, Fields : TStringList; Key : String; Count : Integer) : Boolean;
var
    I, Found : Integer;
begin
    Result := False;
    Found := -1;
    for I := 0 to Job.Count - 1 do
        if Pos(Key + '|', Job[I]) = 1 then
        begin
            if not RequireBuild(Found = -1, 'Duplicate ' + Key + ' record') then Exit;
            Found := I;
        end;
    if not RequireBuild(Found >= 0, 'Missing ' + Key + ' record') then Exit;
    SplitRecord(Job[Found], Fields);
    Result := RequireFields(Fields, Count);
end;

{ Parse the integer and fractional parts separately for every Windows locale. }
function JobNumber(S : String) : Double;
var
    Dot, Sign : Integer;
begin
    Result := 0.0;
    Sign := 1;
    if Copy(S, 1, 1) = '-' then
    begin
        Sign := -1;
        Delete(S, 1, 1);
    end;
    Dot := Pos('.', S);
    if not RequireBuild((Dot > 1) and (Length(S) = Dot + 4), 'Invalid fixed-point number: ' + S) then Exit;
    Result := Sign * (StrToInt(Copy(S, 1, Dot - 1)) + StrToInt(Copy(S, Dot + 1, 4)) / 10000.0);
end;

function JobMM(S : String) : TCoord;
var
    Value : Double;
begin
    Result := 0;
    Value := JobNumber(S);
    if not BuildFailed then Result := MMsToCoord(Value);
end;

function OpenBuildLibrary(Kind, Path : String; var IsNew : Boolean) : IServerDocument;
begin
    BuildDetail := 'Opening ' + Path;
    IsNew := not FileExists(Path);
    if IsNew then
        Result := Client.OpenNewDocument(Kind, '', '', False)
    else
        Result := Client.OpenDocument(Kind, Path);
    if not RequireBuild(Result <> nil, 'Could not open ' + Kind + ' at ' + Path) then Exit;
end;

procedure SaveBuildLibrary(Doc : IServerDocument; Path : String);
begin
    BuildDetail := 'Saving ' + Path;
    if not SameText(Doc.FileName, Path) then
        Doc.SetFileName(Path);
    Doc.Modified := True;
    { DoFileSave takes a format filter. SetFileName supplies the destination. }
    if not RequireBuild(Doc.DoFileSave(''), 'Native save failed for ' + Path) then Exit;
    if not RequireBuild(FileExists(Path), 'Library file was not created: ' + Path) then Exit;
end;

procedure CloseBuildLibrary(var Doc : IServerDocument);
begin
    if Doc = nil then Exit;
    Doc.Modified := False;
    Client.CloseDocument(Doc);
    Doc := nil;
end;

function FindSymbol(Lib : ISch_Lib; Name : String; OnlySymbol : Boolean) : ISch_Component;
var
    C : ISch_Component;
    It : ISch_Iterator;
    CompCount : Integer;
begin
    Result := nil;
    CompCount := 0;
    It := Lib.SchLibIterator_Create;
    if not RequireBuild(It <> nil, 'Could not open the symbol iterator') then Exit;
    try
        It.AddFilter_ObjectSet(MkSet(eSchComponent));
        C := It.FirstSchObject;
        while C <> nil do
        begin
            CompCount := CompCount + 1;
            if SameText(C.LibReference, Name) then
            begin
                if not RequireBuild(Result = nil, 'Multiple schematic components named ' + Name) then Exit;
                Result := C;
            end;
            C := It.NextSchObject;
        end;
    finally
        Lib.SchIterator_Destroy(It);
    end;
    if OnlySymbol then
        if not RequireBuild(CompCount = 1, 'Expected one symbol in new SchLib, found ' + IntToStr(CompCount)) then
            Result := nil;
end;

function SchPrimitiveCount(Comp : ISch_Component; ObjId : Integer) : Integer;
var
    It : ISch_Iterator;
    Obj : Variant;
begin
    Result := 0;
    It := Comp.SchIterator_Create;
    if not RequireBuild(It <> nil, 'Could not open the symbol primitive iterator') then Exit;
    try
        It.AddFilter_ObjectSet(MkSet(ObjId));
        Obj := It.FirstSchObject;
        while Obj <> nil do
        begin
            Result := Result + 1;
            Obj := It.NextSchObject;
        end;
    finally
        Comp.SchIterator_Destroy(It);
    end;
end;

function ElectricalKind(S : String) : TPinElectrical;
begin
    if S = 'input' then Result := eElectricInput
    else if S = 'io' then Result := eElectricIO
    else if S = 'output' then Result := eElectricOutput
    else if S = 'open_collector' then Result := eElectricOpenCollector
    else if S = 'passive' then Result := eElectricPassive
    else if S = 'hi_z' then Result := eElectricHiZ
    else if S = 'open_emitter' then Result := eElectricOpenEmitter
    else if S = 'power' then Result := eElectricPower
    else
    begin
        Result := eElectricPassive;
        RequireBuild(False, 'Unknown electrical type: ' + S);
    end;
end;

procedure AddSymbolPin(Comp : ISch_Component; Fields : TStringList; FontID : Integer);
var
    Pin : ISch_Pin;
    X, Y, Len, PartId : Integer;
    Electrical : TPinElectrical;
begin
    if not RequireBuild((Fields.Count >= 9) and (Fields.Count <= 11), 'Invalid SCH_PIN field count') then Exit;
    BuildDetail := 'Creating symbol pin ' + Fields[1];
    PartId := 1;
    if Fields.Count >= 10 then PartId := StrToInt(Fields[9]);
    if not RequireBuild(PartId >= 1, 'Invalid part ID for pin ' + Fields[1]) then Exit;
    Electrical := ElectricalKind(Fields[7]);
    if BuildFailed then Exit;
    Pin := SchServer.SchObjectFactory(ePin, eCreate_Default);
    if not RequireBuild(Pin <> nil, 'Could not allocate pin ' + Fields[1]) then Exit;
    Pin.OwnerPartId := PartId;
    Pin.OwnerPartDisplayMode := 0;
    Pin.Designator := Fields[1];
    Pin.Name := Fields[2];
    Pin.ShowName := True;
    if Fields.Count = 11 then
        if Fields[10] = '0' then Pin.ShowName := False;
    Pin.ShowDesignator := True;
    if FontID > 0 then
    begin
        try
            Pin.Designator_CustomFontID := FontID;
            Pin.Name_CustomFontID := FontID;
            Pin.Designator_CustomColor := Pin.Color;
            Pin.Name_CustomColor := Pin.Color;
            Pin.Designator_FontMode := ePinItemMode_Custom;
            Pin.Name_FontMode := ePinItemMode_Custom;
        except
            { Older scripting interfaces may not expose pin font overrides. }
        end;
    end;
    X := StrToInt(Fields[3]);
    Y := StrToInt(Fields[4]);
    Len := StrToInt(Fields[5]);
    { Job coordinates are the electrical end. AD stores the body end. }
    case StrToInt(Fields[6]) of
        0:   begin Pin.Orientation := eRotate0;   X := X - Len; end;
        90:  begin Pin.Orientation := eRotate90;  Y := Y - Len; end;
        180: begin Pin.Orientation := eRotate180; X := X + Len; end;
        270: begin Pin.Orientation := eRotate270; Y := Y + Len; end;
    else
    begin
        RequireBuild(False, 'Invalid orientation for pin ' + Fields[1]);
        Exit;
    end;
    end;
    Pin.Location := Point(MilsToCoord(X), MilsToCoord(Y));
    Pin.PinLength := MilsToCoord(Len);
    Pin.Electrical := Electrical;
    Pin.IsHidden := Fields[8] = '1';
    Comp.AddSchObject(Pin);
end;

function MapSchLineWidth(W : Integer) : TSize;
begin
    if W = 0 then Result := eZeroSize
    else if W = 1 then Result := eSmall
    else if W = 2 then Result := eMedium
    else if W = 3 then Result := eLarge
    else
    begin
        Result := eSmall;
        RequireBuild(False, 'Invalid schematic line width: ' + IntToStr(W));
    end;
end;

procedure AddSymbolLine(Comp : ISch_Component; Fields : TStringList);
var
    Obj : Variant;
begin
    if not RequireFields(Fields, 8) then Exit;
    Obj := SchServer.SchObjectFactory(eLine, eCreate_Default);
    Obj.OwnerPartId := StrToInt(Fields[1]);
    Obj.OwnerPartDisplayMode := 0;
    Obj.Location := Point(MilsToCoord(StrToInt(Fields[2])), MilsToCoord(StrToInt(Fields[3])));
    Obj.Corner := Point(MilsToCoord(StrToInt(Fields[4])), MilsToCoord(StrToInt(Fields[5])));
    Obj.LineWidth := MapSchLineWidth(StrToInt(Fields[6]));
    Obj.Color := StrToInt(Fields[7]);
    Comp.AddSchObject(Obj);
end;

procedure AddSymbolArc(Comp : ISch_Component; Fields : TStringList);
var
    Obj : Variant;
begin
    if not RequireFields(Fields, 9) then Exit;
    Obj := SchServer.SchObjectFactory(eArc, eCreate_Default);
    Obj.OwnerPartId := StrToInt(Fields[1]);
    Obj.OwnerPartDisplayMode := 0;
    Obj.Location := Point(MilsToCoord(StrToInt(Fields[2])), MilsToCoord(StrToInt(Fields[3])));
    Obj.Radius := MilsToCoord(StrToInt(Fields[4]));
    Obj.StartAngle := StrToInt(Fields[5]);
    Obj.EndAngle := StrToInt(Fields[6]);
    Obj.LineWidth := MapSchLineWidth(StrToInt(Fields[7]));
    Obj.Color := StrToInt(Fields[8]);
    Comp.AddSchObject(Obj);
end;

procedure AddSymbolEllipse(Comp : ISch_Component; Fields : TStringList);
var
    Obj : Variant;
begin
    if not RequireFields(Fields, 10) then Exit;
    Obj := SchServer.SchObjectFactory(eEllipse, eCreate_Default);
    Obj.OwnerPartId := StrToInt(Fields[1]);
    Obj.OwnerPartDisplayMode := 0;
    Obj.Location := Point(MilsToCoord(StrToInt(Fields[2])), MilsToCoord(StrToInt(Fields[3])));
    Obj.Radius := MilsToCoord(StrToInt(Fields[4]));
    Obj.SecondaryRadius := MilsToCoord(StrToInt(Fields[5]));
    Obj.LineWidth := MapSchLineWidth(StrToInt(Fields[6]));
    Obj.Color := StrToInt(Fields[7]);
    Obj.AreaColor := StrToInt(Fields[8]);
    Obj.IsSolid := Fields[9] = '1';
    Comp.AddSchObject(Obj);
end;

procedure AddSymbolPolygon(Comp : ISch_Component; Fields : TStringList);
var
    Obj : Variant;
    Vertices, Pair : String;
    I, N, Sep, Comma, X, Y : Integer;
begin
    if not RequireFields(Fields, 7) then Exit;
    Vertices := Fields[6];
    N := 1;
    for I := 1 to Length(Vertices) do
        if Vertices[I] = ';' then N := N + 1;
    if not RequireBuild(N >= 3, 'SCH_POLY requires at least three vertices') then Exit;
    Obj := SchServer.SchObjectFactory(ePolygon, eCreate_Default);
    Obj.OwnerPartId := StrToInt(Fields[1]);
    Obj.OwnerPartDisplayMode := 0;
    Obj.SetState_VerticesCount(N);
    for I := 1 to N do
    begin
        Sep := Pos(';', Vertices);
        if Sep = 0 then Sep := Length(Vertices) + 1;
        Pair := Copy(Vertices, 1, Sep - 1);
        Comma := Pos(',', Pair);
        if not RequireBuild((Comma > 1) and (Comma < Length(Pair)), 'Invalid SCH_POLY vertex') then Exit;
        X := StrToInt(Copy(Pair, 1, Comma - 1));
        Y := StrToInt(Copy(Pair, Comma + 1, Length(Pair)));
        Obj.SetState_Vertex(I, Point(MilsToCoord(X), MilsToCoord(Y)));
        Delete(Vertices, 1, Sep);
    end;
    Obj.LineWidth := MapSchLineWidth(StrToInt(Fields[2]));
    Obj.Color := StrToInt(Fields[3]);
    Obj.AreaColor := StrToInt(Fields[4]);
    Obj.IsSolid := Fields[5] = '1';
    Comp.AddSchObject(Obj);
end;

procedure AddSymbolParameter(Comp : ISch_Component; Fields : TStringList; FontID : Integer);
var
    Param : ISch_Parameter;
    IsCustom, Visible : Boolean;
begin
    if not RequireFields(Fields, 6) then Exit;
    BuildDetail := 'Writing symbol parameter ' + Fields[1];
    if Fields[1] = 'Description' then
    begin
        Comp.ComponentDescription := Fields[2];
        Exit;
    end
    else if Fields[1] = 'Designator' then
    begin
        Param := Comp.Designator;
    end
    else if Fields[1] = 'Comment' then
    begin
        Param := Comp.Comment;
    end
    else
    begin
        Param := SchServer.SchObjectFactory(eParameter, eCreate_Default);
        if not RequireBuild(Param <> nil, 'Could not allocate parameter ' + Fields[1]) then Exit;
        Param.Name := Fields[1];
        Param.OwnerPartId := 0;
        Param.OwnerPartDisplayMode := 0;
    end;
    IsCustom := (Fields[1] <> 'Designator') and (Fields[1] <> 'Comment');
    Visible := Fields[3] = '1';
    Param.Text := Fields[2];
    Param.IsHidden := not Visible;
    if Visible then
        Param.Location := Point(MilsToCoord(StrToInt(Fields[4])), MilsToCoord(StrToInt(Fields[5])));
    if IsCustom then Comp.AddSchObject(Param);
    if FontID > 0 then
    begin
        try
            Param.FontID := FontID;
        except
            { Independent R2 checks the font actually persisted to the library. }
        end;
    end;
end;

procedure VerifySymbolLink(Comp : ISch_Component; Footprint : String);
var
    It : ISch_Iterator;
    Link : ISch_Implementation;
begin
    It := Comp.SchIterator_Create;
    if not RequireBuild(It <> nil, 'Could not open the saved symbol model iterator') then Exit;
    try
        It.AddFilter_ObjectSet(MkSet(eImplementation));
        Link := It.FirstSchObject;
        if not RequireBuild(Link <> nil, 'Saved symbol footprint link missing') then Exit;
        if not RequireBuild(SameText(Link.ModelType, cDocKind_PcbLib) and SameText(Link.ModelName, Footprint)
                            and Link.IsCurrent, 'Saved symbol footprint link differs') then Exit;
    finally
        Comp.SchIterator_Destroy(It);
    end;
end;

function CountJobRecords(Job : TStringList; Key : String) : Integer;
var
    I : Integer;
begin
    Result := 0;
    for I := 0 to Job.Count - 1 do
        if Pos(Key + '|', Job[I]) = 1 then Result := Result + 1;
end;

function SymbolFontID : Integer;
begin
    try
        Result := SchServer.FontManager.GetFontID(10, 0, False, False, False, False, 'Arial');
    except
        Result := 0;
    end;
end;

function SymbolGraphicCount(Job : TStringList) : Integer;
begin
    Result := CountJobRecords(Job, 'SCH_LINE') + CountJobRecords(Job, 'SCH_ARC')
            + CountJobRecords(Job, 'SCH_ELLIPSE') + CountJobRecords(Job, 'SCH_POLY');
end;

procedure UpsertSymbol(Lib : ISch_Lib; Job, Fields : TStringList; PcbName : String;
                       IsNew : Boolean; FontID : Integer);
var
    Comp, Old : ISch_Component;
    Frame : ISch_Rectangle;
    FootprintLink : ISch_Implementation;
    Name, Footprint : String;
    I, P, PartCount, AreaColor, LineColor, GraphicCount : Integer;
    ReuseDefault, IsSolid : Boolean;
begin
    BuildDetail := 'Reading SCH_COMP';
    if not FindRecord(Job, Fields, 'SCH_COMP', 13) then Exit;
    Name := Fields[1];
    Footprint := Fields[5];
    PartCount := CountJobRecords(Job, 'SCH_PART');
    GraphicCount := SymbolGraphicCount(Job);
    if not RequireBuild(PartCount <> 1, 'SCH_PART requires at least two parts') then Exit;
    if PartCount > 1 then
    begin
        IsSolid := Fields[10] = '1';
        AreaColor := StrToInt(Fields[11]);
        LineColor := StrToInt(Fields[12]);
    end;
    ReuseDefault := False;
    if IsNew then
    begin
        BuildDetail := 'Checking the default schematic component';
        Old := FindSymbol(Lib, 'Component_1', False);
        if BuildFailed then Exit;
        if Old <> nil then
        begin
            I := SchPrimitiveCount(Old, ePin);
            if BuildFailed then Exit;
            I := I + SchPrimitiveCount(Old, eRectangle);
            if BuildFailed then Exit;
            I := I + SchPrimitiveCount(Old, eImplementation);
            if not RequireBuild(I = 0, 'Default Component_1 is not empty') then Exit;
            Comp := Old;
            ReuseDefault := True;
        end;
    end;
    if not ReuseDefault then
    begin
        BuildDetail := 'Replacing symbol ' + Name;
        Old := FindSymbol(Lib, Name, False);
        if BuildFailed then Exit;
        if Old <> nil then Lib.RemoveSchComponent(Old);
        Comp := SchServer.SchObjectFactory(eSchComponent, eCreate_Default);
    end;
    if not RequireBuild(Comp <> nil, 'Could not allocate symbol ' + Name) then Exit;
    Comp.LibReference := Name;
    if PartCount > 1 then
        for P := 2 to PartCount do Comp.AddPart;
    Comp.CurrentPartID := 1;
    Comp.Location := Point(0, 0);
    Comp.Designator.Text := Fields[2];
    if Copy(Fields[2], Length(Fields[2]), 1) <> '?' then
        Comp.Designator.Text := Fields[2] + '?';
    Comp.Comment.Text := Fields[3];
    Comp.ComponentDescription := Fields[4];

    if (PartCount = 0) and (GraphicCount = 0) then
    begin
        BuildDetail := 'Drawing symbol outline for ' + Name;
        Frame := SchServer.SchObjectFactory(eRectangle, eCreate_Default);
        if not RequireBuild(Frame <> nil, 'Could not allocate the schematic outline') then Exit;
        Frame.OwnerPartId := 1;
        Frame.OwnerPartDisplayMode := 0;
        Frame.Location := Point(MilsToCoord(StrToInt(Fields[6])), MilsToCoord(StrToInt(Fields[7])));
        Frame.Corner := Point(MilsToCoord(StrToInt(Fields[8])), MilsToCoord(StrToInt(Fields[9])));
        Frame.IsSolid := Fields[10] = '1';
        Frame.AreaColor := StrToInt(Fields[11]);
        Frame.Color := StrToInt(Fields[12]);
        Comp.AddSchObject(Frame);
    end;

    for I := 1 to Job.Count - 1 do
    begin
        if (GraphicCount = 0) and (Pos('SCH_PART|', Job[I]) = 1) then
        begin
            SplitRecord(Job[I], Fields);
            if not RequireFields(Fields, 6) then Exit;
            BuildDetail := 'Drawing symbol outline for ' + Name + ' part ' + Fields[1];
            Frame := SchServer.SchObjectFactory(eRectangle, eCreate_Default);
            if not RequireBuild(Frame <> nil, 'Could not allocate the schematic outline') then Exit;
            Frame.OwnerPartId := StrToInt(Fields[1]);
            Frame.OwnerPartDisplayMode := 0;
            Frame.Location := Point(MilsToCoord(StrToInt(Fields[2])), MilsToCoord(StrToInt(Fields[3])));
            Frame.Corner := Point(MilsToCoord(StrToInt(Fields[4])), MilsToCoord(StrToInt(Fields[5])));
            Frame.IsSolid := IsSolid;
            Frame.AreaColor := AreaColor;
            Frame.Color := LineColor;
            Comp.AddSchObject(Frame);
        end
        else if Pos('SCH_PARAM|', Job[I]) = 1 then
        begin
            SplitRecord(Job[I], Fields);
            AddSymbolParameter(Comp, Fields, FontID);
            if BuildFailed then Exit;
        end
        else if Pos('SCH_PIN|', Job[I]) = 1 then
        begin
            SplitRecord(Job[I], Fields);
            AddSymbolPin(Comp, Fields, FontID);
            if BuildFailed then Exit;
        end
        else if Pos('SCH_LINE|', Job[I]) = 1 then
        begin
            SplitRecord(Job[I], Fields);
            AddSymbolLine(Comp, Fields);
        end
        else if Pos('SCH_ARC|', Job[I]) = 1 then
        begin
            SplitRecord(Job[I], Fields);
            AddSymbolArc(Comp, Fields);
        end
        else if Pos('SCH_ELLIPSE|', Job[I]) = 1 then
        begin
            SplitRecord(Job[I], Fields);
            AddSymbolEllipse(Comp, Fields);
        end
        else if Pos('SCH_POLY|', Job[I]) = 1 then
        begin
            SplitRecord(Job[I], Fields);
            AddSymbolPolygon(Comp, Fields);
        end;
        if BuildFailed then Exit;
    end;
    BuildDetail := 'Linking footprint ' + Footprint + ' to ' + Name;
    FootprintLink := Comp.AddSchImplementation;
    if not RequireBuild(FootprintLink <> nil, 'Could not allocate footprint implementation') then Exit;
    FootprintLink.ModelType := cDocKind_PcbLib;
    FootprintLink.ModelName := Footprint;
    FootprintLink.AddDataFileLink(Footprint, PcbName, cDocKind_PcbLib);
    FootprintLink.IsCurrent := True;
    if not ReuseDefault then
    begin
        Lib.AddSchComponent(Comp);
        SchServer.RobotManager.SendMessage(Lib.I_ObjectAddress, c_BroadCast,
                                          SCHM_PrimitiveRegistration, Comp.I_ObjectAddress);
    end;
    Lib.CurrentSchComponent := Comp;
end;

procedure VerifySavedSymbol(Lib : ISch_Lib; Job, Fields, Report : TStringList; IsNew : Boolean);
var
    Comp : ISch_Component;
    Name, Footprint : String;
    Pins, PartCount, ExpectedRects, Lines, Arcs, Ellipses, Polys, GraphicCount : Integer;
begin
    if not FindRecord(Job, Fields, 'SCH_COMP', 13) then Exit;
    Name := Fields[1];
    Footprint := Fields[5];
    BuildDetail := 'Verifying saved symbol ' + Name;
    Pins := CountJobRecords(Job, 'SCH_PIN');
    PartCount := CountJobRecords(Job, 'SCH_PART');
    Lines := CountJobRecords(Job, 'SCH_LINE');
    Arcs := CountJobRecords(Job, 'SCH_ARC');
    Ellipses := CountJobRecords(Job, 'SCH_ELLIPSE');
    Polys := CountJobRecords(Job, 'SCH_POLY');
    GraphicCount := Lines + Arcs + Ellipses + Polys;
    ExpectedRects := PartCount;
    if PartCount = 0 then ExpectedRects := 1;
    if GraphicCount > 0 then ExpectedRects := 0;
    Comp := FindSymbol(Lib, Name, IsNew);
    if not RequireBuild(Comp <> nil, 'Saved symbol missing: ' + Name) then Exit;
    if not RequireBuild(SchPrimitiveCount(Comp, ePin) = Pins, 'Saved pin count differs: ' + Name) then Exit;
    if not RequireBuild(SchPrimitiveCount(Comp, eRectangle) = ExpectedRects, 'Saved outline count differs: ' + Name) then Exit;
    if GraphicCount > 0 then
    begin
        if not RequireBuild(SchPrimitiveCount(Comp, eLine) = Lines, 'Saved line count differs: ' + Name) then Exit;
        if not RequireBuild(SchPrimitiveCount(Comp, eArc) = Arcs, 'Saved arc count differs: ' + Name) then Exit;
        if not RequireBuild(SchPrimitiveCount(Comp, eEllipse) = Ellipses, 'Saved ellipse count differs: ' + Name) then Exit;
        if not RequireBuild(SchPrimitiveCount(Comp, ePolygon) = Polys, 'Saved polygon count differs: ' + Name) then Exit;
        if Report <> nil then
        begin
            Report.Add('SCH_LINES=' + IntToStr(Lines));
            Report.Add('SCH_ARCS=' + IntToStr(Arcs));
            Report.Add('SCH_ELLIPSES=' + IntToStr(Ellipses));
            Report.Add('SCH_POLYS=' + IntToStr(Polys));
        end;
    end;
    VerifySymbolLink(Comp, Footprint);
    if BuildFailed then Exit;
    if Report = nil then Exit;
    Report.Add('SCH_COMPONENT=' + WireEncode(Name));
    if IsNew then Report.Add('SCH_COMP_COUNT=1');
    Report.Add('SCH_PARAMS=' + IntToStr(CountJobRecords(Job, 'SCH_PARAM')));
    Report.Add('SCH_PINS=' + IntToStr(Pins));
    if PartCount > 1 then Report.Add('SCH_PARTS=' + IntToStr(PartCount));
end;

procedure BuildSymbol(Job, Fields, Report : TStringList; Path, PcbPath : String; CloseAfter : Boolean);
var
    Lib : ISch_Lib;
    FontID : Integer;
    IsNew, Reopened : Boolean;
begin
    BuildStep := 'SCH open';
    SchDoc := OpenBuildLibrary('SCHLIB', Path, IsNew);
    if BuildFailed then Exit;
    Client.ShowDocument(SchDoc);
    Lib := SchServer.GetCurrentSchDocument;
    if not RequireBuild(Lib <> nil, 'Could not get the schematic library interface') then Exit;
    BuildStep := 'SCH upsert';
    FontID := SymbolFontID;
    SchServer.ProcessControl.PreProcess(Lib, '');
    try
        UpsertSymbol(Lib, Job, Fields, ExtractFileName(PcbPath), IsNew, FontID);
    finally
        SchServer.ProcessControl.PostProcess(Lib, '');
    end;
    if BuildFailed then Exit;

    BuildStep := 'SCH save';
    SaveBuildLibrary(SchDoc, Path);
    if BuildFailed then Exit;
    BuildStep := 'SCH reopen';
    CloseBuildLibrary(SchDoc);
    if not RequireBuild(FileExists(Path), 'Saved SchLib vanished before reopen') then Exit;
    SchDoc := OpenBuildLibrary('SCHLIB', Path, Reopened);
    if not RequireBuild(not Reopened, 'Saved SchLib vanished before reopen') then Exit;
    Client.ShowDocument(SchDoc);
    Lib := SchServer.GetCurrentSchDocument;
    if not RequireBuild(Lib <> nil, 'Could not get the reopened schematic library interface') then Exit;
    VerifySavedSymbol(Lib, Job, Fields, Report, IsNew);
    if BuildFailed then Exit;
    if CloseAfter then CloseBuildLibrary(SchDoc);
end;

{ Copy one SCH_COMP group and leave Index at the next group or the end. }
procedure ReadBatchSymbol(Job, SymbolJob : TStringList; var Index : Integer);
begin
    SymbolJob.Clear;
    SymbolJob.Add(Job[Index]);
    Index := Index + 1;
    while Index < Job.Count do
    begin
        if Pos('SCH_COMP|', Job[Index]) = 1 then Exit;
        SymbolJob.Add(Job[Index]);
        Index := Index + 1;
    end;
end;

procedure ExecuteSchBatchJob(Job, Fields, Report : TStringList);
var
    Lib : ISch_Lib;
    Old : ISch_Component;
    SymbolJob : TStringList;
    SchPath, PcbName, DelName : String;
    Count, Index, FontID, FirstCompIndex, DelCount, I : Integer;
    IsNew, CloseAfter : Boolean;
begin
    BuildStep := 'SCH batch metadata';
    if not FindRecord(Job, Fields, 'META_SCH_BATCH', 6) then Exit;
    Count := StrToInt(Fields[1]);
    if not RequireBuild((Count > 0) and (CountJobRecords(Job, 'SCH_COMP') = Count),
                        'Schematic batch count differs from SCH_COMP records') then Exit;
    SchPath := Fields[2];
    PcbName := Fields[3];
    if not RequireBuild(SameText(Fields[4], WireDecode(RESULT_FILE_PATH)), 'Job and config result paths differ') then Exit;
    CloseAfter := Fields[5] = '1';

    Index := 1;
    DelCount := 0;
    while Index < Job.Count do
    begin
        if Pos('SCH_DELETE|', Job[Index]) <> 1 then Break;
        SplitRecord(Job[Index], Fields);
        if not RequireFields(Fields, 2) then Exit;
        if not RequireBuild(Trim(Fields[1]) <> '', 'Empty SCH_DELETE symbol name') then Exit;
        DelCount := DelCount + 1;
        Index := Index + 1;
    end;
    FirstCompIndex := Index;
    if not RequireBuild(FirstCompIndex < Job.Count, 'Missing SCH_COMP after batch header') then Exit;
    if not RequireBuild(Pos('SCH_COMP|', Job[FirstCompIndex]) = 1,
                        'Expected SCH_COMP after batch header or deletions') then Exit;
    if not RequireBuild(CountJobRecords(Job, 'SCH_DELETE') = DelCount,
                        'SCH_DELETE records must precede the first SCH_COMP') then Exit;

    BuildStep := 'SCH batch open';
    if not RequireBuild(FileExists(SchPath), 'Schematic batch requires an existing SchLib') then Exit;
    SchDoc := OpenBuildLibrary('SCHLIB', SchPath, IsNew);
    if not RequireBuild(not IsNew, 'Schematic batch requires an existing SchLib') then Exit;
    Client.ShowDocument(SchDoc);
    Lib := SchServer.GetCurrentSchDocument;
    if not RequireBuild(Lib <> nil, 'Could not get the schematic library interface') then Exit;
    FontID := SymbolFontID;

    SymbolJob := TStringList.Create;
    try
        BuildStep := 'SCH batch upsert';
        Index := FirstCompIndex;
        SchServer.ProcessControl.PreProcess(Lib, '');
        try
            while Index < Job.Count do
            begin
                ReadBatchSymbol(Job, SymbolJob, Index);
                UpsertSymbol(Lib, SymbolJob, Fields, PcbName, False, FontID);
                if BuildFailed then Exit;
            end;
            BuildStep := 'SCH batch delete';
            for I := 1 to FirstCompIndex - 1 do
            begin
                SplitRecord(Job[I], Fields);
                if BuildFailed then Exit;
                DelName := Fields[1];
                Old := FindSymbol(Lib, DelName, False);
                if not RequireBuild(Old <> nil, 'Symbol to delete not found: ' + DelName) then Exit;
                Lib.RemoveSchComponent(Old);
            end;
        finally
            SchServer.ProcessControl.PostProcess(Lib, '');
        end;

        BuildStep := 'SCH batch save';
        SaveBuildLibrary(SchDoc, SchPath);
        if BuildFailed then Exit;
        BuildStep := 'SCH batch reopen';
        CloseBuildLibrary(SchDoc);
        if not RequireBuild(FileExists(SchPath), 'Saved SchLib vanished before reopen') then Exit;
        SchDoc := OpenBuildLibrary('SCHLIB', SchPath, IsNew);
        if not RequireBuild(not IsNew, 'Saved SchLib vanished before reopen') then Exit;
        Client.ShowDocument(SchDoc);
        Lib := SchServer.GetCurrentSchDocument;
        if not RequireBuild(Lib <> nil, 'Could not get the reopened schematic library interface') then Exit;
        Index := FirstCompIndex;
        while Index < Job.Count do
        begin
            ReadBatchSymbol(Job, SymbolJob, Index);
            VerifySavedSymbol(Lib, SymbolJob, Fields, nil, False);
            if BuildFailed then Exit;
        end;
        for I := 1 to FirstCompIndex - 1 do
        begin
            SplitRecord(Job[I], Fields);
            if BuildFailed then Exit;
            DelName := Fields[1];
            if not RequireBuild(FindSymbol(Lib, DelName, False) = nil,
                                'Deleted symbol still present after save: ' + DelName) then Exit;
        end;
        if CloseAfter then CloseBuildLibrary(SchDoc);
        Report.Add('SCH_BATCH_COUNT=' + IntToStr(Count));
        if DelCount > 0 then Report.Add('SCH_DELETE_COUNT=' + IntToStr(DelCount));
    finally
        SymbolJob.Free;
    end;
end;

function BuildLayer(Name : String) : Integer;
var
    N : Integer;
begin
    if Name = 'TopLayer' then Result := eTopLayer
    else if Name = 'MultiLayer' then Result := eMultiLayer
    else if Name = 'TopOverlay' then Result := eTopOverlay
    else if Name = 'TopPaste' then Result := eTopPaste
    else if Name = 'TopSolder' then Result := eTopSolder
    else if Name = 'Mechanical13' then Result := eMechanical13
    else if Name = 'Mechanical15' then Result := eMechanical15
    else
    begin
        Result := 0;
        if not RequireBuild(Copy(Name, 1, 10) = 'Mechanical', 'Unknown PCB layer: ' + Name) then Exit;
        N := StrToIntDef(Copy(Name, 11, Length(Name)), 0);
        if not RequireBuild((N >= 1) and (N <= 1024), 'Invalid mechanical layer: ' + Name) then Exit;
        if N <= 16 then Result := eMechanical1 + N - 1
        else Result := LayerUtils.MechanicalLayer(N);
    end;
end;

function EnableMechanicalLayer(Board : IPCB_Board; LayerName : String; Layer : Integer) : Boolean;
var
    LayerObject : IPCB_LayerObject;
    MechLayer : IPCB_MechanicalLayer;
    N : Integer;
begin
    Result := True;
    if Copy(LayerName, 1, 10) <> 'Mechanical' then Exit;
    Result := False;
    N := StrToIntDef(Copy(LayerName, 11, Length(LayerName)), 0);
    if N <= 16 then
    begin
        try
            LayerObject := Board.LayerStack.LayerObject[Layer];
            if LayerObject <> nil then
            begin
                LayerObject.MechanicalLayerEnabled := True;
                Result := LayerObject.MechanicalLayerEnabled;
            end;
        except
            Result := False;
        end;
        if Result then Exit;
    end;
    try
        MechLayer := Board.MasterLayerStack.GetMechanicalLayer(N);
        if MechLayer <> nil then
        begin
            MechLayer.MechanicalLayerEnabled := True;
            Result := MechLayer.MechanicalLayerEnabled;
        end;
    except
        Result := False;
    end;
    Result := RequireBuild(Result, 'Could not enable mechanical layer ' + LayerName + ' through either layer stack');
end;

function SetPairKind(Pairs : IPCB_MechanicalLayerPairs; PairIndex, Kind : Integer) : String;
var
    CurrentKind : Integer;
begin
    { AD23 23.8.1.32 can hang when enumerating a saved pair.
      R3-PCB-011 verifies the saved pair orientation and kind. }
    if PairIndex < 0 then
    begin
        Result := 'existing_pair';
        Exit;
    end;

    Result := 'kind_unverified';
    try
        CurrentKind := Pairs.LayerPairKind[PairIndex];
        if not RequireBuild((CurrentKind = 0) or (CurrentKind = Kind),
                            'New mechanical pair has a conflicting kind') then Exit;
        if CurrentKind = 0 then Pairs.LayerPairKind[PairIndex] := Kind;
        if Pairs.LayerPairKind[PairIndex] = Kind then Result := 'kind_verified';
    except
        { The legacy pair still flips correctly when the kind property is unavailable. }
        Result := 'kind_unverified';
    end;
end;

procedure ConfigurePair(Board : IPCB_Board; Fields, Report : TStringList);
var
    A, B, PairIndex, Kind : Integer;
    Pairs : IPCB_MechanicalLayerPairs;
    PairName, Status, PairAction : String;
begin
    if not RequireFields(Fields, 4) then Exit;
    PairName := Fields[1] + '/' + Fields[2];
    if Report.Values['MECH_PAIR_STATUS'] = 'not_started' then
        Report.Values['MECH_PAIR_STATUS'] := 'checking';
    BuildDetail := 'Reading mechanical pair ' + PairName;
    if Fields[3] = 'Assembly' then Kind := 1
    else if Fields[3] = 'Courtyard' then Kind := 5
    else
    begin
        RequireBuild(False, 'Unknown mechanical layer pair kind: ' + Fields[3]);
        Report.Values['MECH_PAIR_STATUS'] := 'failed';
        Exit;
    end;
    { Kind IDs are the SDK's assembly and courtyard values. }
    try
        try
            A := BuildLayer(Fields[1]);
            if BuildFailed then Exit;
            B := BuildLayer(Fields[2]);
            if BuildFailed then Exit;
            if not EnableMechanicalLayer(Board, Fields[1], A) then Exit;
            if not EnableMechanicalLayer(Board, Fields[2], B) then Exit;
            BuildDetail := 'Checking existing mechanical pair ' + PairName;
            { The pair API uses V7 layer IDs. Retain the numeric TLayer mapping
              when the legacy layer utilities are the only available adapter. }
            try
                A := LayerUtils.MechanicalLayer(StrToInt(Copy(Fields[1], 11, Length(Fields[1]))));
                B := LayerUtils.MechanicalLayer(StrToInt(Copy(Fields[2], 11, Length(Fields[2]))));
            except
                A := BuildLayer(Fields[1]);
                B := BuildLayer(Fields[2]);
            end;
            if BuildFailed then Exit;
            Pairs := Board.MechanicalPairs;
            if not RequireBuild(Pairs <> nil, 'MechanicalPairs API is unavailable') then Exit;
            PairIndex := -1;
            PairAction := 'existing';
            if not Pairs.PairDefined(A, B) then
            begin
                if not RequireBuild(not (Pairs.LayerUsed(A) or Pairs.LayerUsed(B)),
                                    'Layer already belongs to another mechanical pair: ' + PairName) then Exit;
                BuildDetail := 'Adding mechanical pair ' + PairName;
                PairIndex := Pairs.AddPair(A, B);
                PairAction := 'added';
            end;
            if not RequireBuild(Pairs.PairDefined(A, B), 'AD23 did not register mechanical pair ' + PairName) then Exit;
            BuildDetail := 'Checking mechanical pair kind for ' + PairName;
            Status := SetPairKind(Pairs, PairIndex, Kind);
            if BuildFailed then Exit;
            Report.Values['MECH_PAIR_' + UpperCase(Fields[3])] := PairName + ' ' + PairAction + ' ' + Status;
            if Status = 'kind_unverified' then
                Report.Values['MECH_PAIR_STATUS'] := 'paired_kind_unverified'
            else if Report.Values['MECH_PAIR_STATUS'] = 'checking' then
                Report.Values['MECH_PAIR_STATUS'] := 'paired';
        except
            RequireBuild(False, 'Mechanical pair API failed while ' + BuildDetail);
        end;
    finally
        if BuildFailed then
        begin
            Report.Values['MECH_PAIR_STATUS'] := 'failed';
            Report.Values['MECH_PAIR_' + UpperCase(Fields[3])] := WireEncode(PairName + ' ' + BuildDetail);
        end;
    end;
end;

function FindFootprint(Lib : IPCB_Library; Name : String) : IPCB_LibComponent;
var
    It : IPCB_LibraryIterator;
    Comp : IPCB_LibComponent;
begin
    Result := nil;
    It := Lib.LibraryIterator_Create;
    if not RequireBuild(It <> nil, 'Could not open the footprint iterator') then Exit;
    try
        It.SetState_FilterAll;
        Comp := It.FirstPCBObject;
        while Comp <> nil do
        begin
            if SameText(Comp.Name, Name) then
            begin
                if not RequireBuild(Result = nil, 'Multiple PCB footprints named ' + Name) then Exit;
                Result := Comp;
            end;
            Comp := It.NextPCBObject;
        end;
    finally
        Lib.LibraryIterator_Destroy(It);
    end;
end;

procedure AddFootprintObject(Comp : IPCB_LibComponent; Obj : IPCB_Primitive);
begin
    Comp.AddPCBObject(Obj);
    PCBServer.SendMessageToRobots(Comp.I_ObjectAddress, c_Broadcast,
                                 PCBM_BoardRegisteration, Obj.I_ObjectAddress);
end;

procedure AddFootprintPad(Comp : IPCB_LibComponent; F, Flags : TStringList);
var
    Pad : IPCB_Pad;
    PadCache : V7_PadCache;
    Layer : Integer;
begin
    if F.Count <> 13 then
        if not RequireFields(F, 15) then Exit;
    if not RequireFields(Flags, 5) then Exit;
    BuildDetail := 'Creating PCB pad ' + F[1];
    Layer := BuildLayer(F[7]);
    if BuildFailed then Exit;
    Pad := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
    if not RequireBuild(Pad <> nil, 'Could not allocate pad ' + F[1]) then Exit;
    Pad.Name := F[1];
    Pad.X := Comp.X + JobMM(F[2]);
    Pad.Y := Comp.Y + JobMM(F[3]);
    Pad.TopXSize := JobMM(F[4]);
    Pad.TopYSize := JobMM(F[5]);
    Pad.Layer := Layer;
    Pad.HoleSize := JobMM(F[8]);
    Pad.Rotation := JobNumber(F[9]);
    Pad.Plated := Flags[2] = '1';
    if F[6] = 'rect' then Pad.TopShape := eRectangular
    else if (F[6] = 'round') or (F[6] = 'oval') then Pad.TopShape := eRounded
    else
    begin
        if not RequireBuild(F[6] = 'rounded_rect', 'Unknown PCB pad shape: ' + F[6]) then Exit;
        Pad.TopShape := eRoundedRectangular;
        Pad.SetState_StackCRPctOnLayer(eTopLayer, Round(JobNumber(F[12])));
    end;
    if F.Count = 15 then
    begin
        if JobNumber(F[13]) > 0 then
        begin
            Pad.HoleType := eSlotHole;
            Pad.HoleWidth := JobMM(F[13]);
            Pad.HoleRotation := JobNumber(F[14]);
        end;
    end;
    Pad.IsTenting_Top := Flags[3] <> '1';
    Pad.IsTenting_Bottom := (Pad.Layer = eMultiLayer) and (Flags[3] <> '1');
    Pad.SetState_PasteMaskUsePercent(False);
    PadCache := Pad.Cache;
    if Flags[3] <> '1' then
        PadCache.SolderMaskExpansion := MilsToCoord(-99999)
    else
        PadCache.SolderMaskExpansion := JobMM(F[10]);
    PadCache.SolderMaskExpansionValid := eCacheManual;
    PadCache.PasteMaskExpansion := JobMM(F[11]);
    PadCache.PasteMaskExpansionValid := eCacheManual;
    Pad.Cache := PadCache;
    Pad.SetState_PasteMaskEnabled(Flags[4] = '1');
    if BuildFailed then Exit;
    AddFootprintObject(Comp, Pad);
end;

procedure AddFootprintTrack(Board : IPCB_Board; Comp : IPCB_LibComponent; F : TStringList);
var
    Track : IPCB_Track;
    Layer : Integer;
begin
    if not RequireFields(F, 7) then Exit;
    Layer := BuildLayer(F[1]);
    if BuildFailed then Exit;
    if not EnableMechanicalLayer(Board, F[1], Layer) then Exit;
    Track := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    if not RequireBuild(Track <> nil, 'Could not allocate PCB track') then Exit;
    Track.Layer := Layer;
    Track.X1 := Comp.X + JobMM(F[2]);
    Track.Y1 := Comp.Y + JobMM(F[3]);
    Track.X2 := Comp.X + JobMM(F[4]);
    Track.Y2 := Comp.Y + JobMM(F[5]);
    Track.Width := JobMM(F[6]);
    if BuildFailed then Exit;
    AddFootprintObject(Comp, Track);
end;

procedure AddFootprintArc(Board : IPCB_Board; Comp : IPCB_LibComponent; F : TStringList);
var
    Arc : IPCB_Arc;
    Layer : Integer;
begin
    if not RequireFields(F, 8) then Exit;
    Layer := BuildLayer(F[1]);
    if BuildFailed then Exit;
    if not EnableMechanicalLayer(Board, F[1], Layer) then Exit;
    Arc := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    if not RequireBuild(Arc <> nil, 'Could not allocate PCB arc') then Exit;
    Arc.Layer := Layer;
    Arc.XCenter := Comp.X + JobMM(F[2]);
    Arc.YCenter := Comp.Y + JobMM(F[3]);
    Arc.Radius := JobMM(F[4]);
    Arc.StartAngle := JobNumber(F[5]);
    Arc.EndAngle := JobNumber(F[6]);
    Arc.LineWidth := JobMM(F[7]);
    if BuildFailed then Exit;
    AddFootprintObject(Comp, Arc);
end;

procedure AddFootprintFill(Board : IPCB_Board; Comp : IPCB_LibComponent; F : TStringList);
var
    Fill : IPCB_Fill;
    Layer : Integer;
begin
    if not RequireFields(F, 6) then Exit;
    Layer := BuildLayer(F[1]);
    if BuildFailed then Exit;
    if not EnableMechanicalLayer(Board, F[1], Layer) then Exit;
    Fill := PCBServer.PCBObjectFactory(eFillObject, eNoDimension, eCreate_Default);
    if not RequireBuild(Fill <> nil, 'Could not allocate PCB fill') then Exit;
    Fill.Layer := Layer;
    Fill.X1Location := Comp.X + JobMM(F[2]);
    Fill.Y1Location := Comp.Y + JobMM(F[3]);
    Fill.X2Location := Comp.X + JobMM(F[4]);
    Fill.Y2Location := Comp.Y + JobMM(F[5]);
    if BuildFailed then Exit;
    AddFootprintObject(Comp, Fill);
end;

procedure AddFootprintRegion(Board : IPCB_Board; Comp : IPCB_LibComponent; F : TStringList);
var
    Reg, Contour : Variant;
    Layer, Sep, Comma, Vertices : Integer;
    Points, Pair, Xs, Ys : String;
begin
    if not RequireFields(F, 3) then Exit;
    Layer := BuildLayer(F[1]);
    if BuildFailed then Exit;
    if not EnableMechanicalLayer(Board, F[1], Layer) then Exit;
    Reg := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);
    Reg.Layer := Layer;
    Reg.Kind := eRegionKind_Copper;
    Contour := PCBServer.PCBContourFactory;
    Points := F[2];
    Vertices := 0;
    while Length(Points) > 0 do
    begin
        Sep := Pos(';', Points);
        if Sep = 0 then Sep := Length(Points) + 1;
        Pair := Copy(Points, 1, Sep - 1);
        Comma := Pos(',', Pair);
        if not RequireBuild((Comma > 1) and (Comma < Length(Pair)), 'Invalid PCB_REGION vertex') then Exit;
        Xs := Copy(Pair, 1, Comma - 1);
        Ys := Copy(Pair, Comma + 1, Length(Pair));
        Contour.AddPoint(Comp.X + JobMM(Xs), Comp.Y + JobMM(Ys));
        if BuildFailed then Exit;
        Vertices := Vertices + 1;
        Delete(Points, 1, Sep);
    end;
    if not RequireBuild(Vertices >= 3, 'PCB_REGION requires at least three vertices') then Exit;
    Reg.SetOutlineContour(Contour);
    AddFootprintObject(Comp, Reg);
end;

procedure AddFootprintStep(Board : IPCB_Board; Comp : IPCB_LibComponent; F : TStringList);
var
    Body : IPCB_ComponentBody;
    Model : IPCB_Model;
    StepPath : String;
    Layer, DX, DY, DZ : Integer;
    RX, RY, RZ : Double;
begin
    if not RequireFields(F, 11) then Exit;
    StepPath := F[1];
    BuildDetail := 'Loading and embedding STEP from ' + StepPath;
    if not RequireBuild(F[10] = '1', 'STEP must be embedded') then Exit;
    if not RequireBuild(FileExists(StepPath), 'STEP file disappeared: ' + StepPath) then Exit;
    Layer := BuildLayer(F[2]);
    if BuildFailed then Exit;
    DX := JobMM(F[3]);
    DY := JobMM(F[4]);
    DZ := JobMM(F[5]);
    RX := JobNumber(F[7]);
    RY := JobNumber(F[8]);
    RZ := JobNumber(F[9]);
    if BuildFailed then Exit;
    if not EnableMechanicalLayer(Board, F[2], Layer) then Exit;
    Body := PCBServer.PCBObjectFactory(eComponentBodyObject, eNoDimension, eCreate_Default);
    if not RequireBuild(Body <> nil, 'Could not allocate 3D body') then Exit;
    Body.Layer := Layer;
    { AD23 populates the STEP identifier from the imported model. }
    Model := Body.ModelFactory_FromFilename(StepPath, True);
    if not RequireBuild(Model <> nil, 'AD23 could not import STEP: ' + StepPath) then Exit;
    try
        Model.Embed := True;
        Model.SetState(RX, RY, RZ, DZ);
        Body.Model := Model;
        Body.SetState_FromModel;
    finally
        Body.ModelFactory_Destroy(Model);
    end;
    { A generic STEP derives both heights from its real extent, including pin tails. }
    if not RequireBuild(Body.OverallHeight > Body.StandoffHeight, 'STEP has an invalid Z envelope') then Exit;
    if not RequireBuild(Comp.Height = JobMM(F[6]), 'STEP nominal height differs from footprint height') then Exit;
    Body.MoveByXY(Comp.X + DX, Comp.Y + DY);
    AddFootprintObject(Comp, Body);
end;

procedure VerifyFootprint(Comp : IPCB_LibComponent; Pads, Tracks, Arcs, Fills, Regions, StepLayer : Integer);
var
    It : IPCB_GroupIterator;
    Body : IPCB_ComponentBody;
    Model : IPCB_Model;
begin
    if not RequireBuild(Comp <> nil, 'Saved PCB footprint missing') then Exit;
    if not RequireBuild(Comp.GetPrimitiveCount(MkSet(ePadObject)) = Pads, 'Saved PCB pad count differs') then Exit;
    if not RequireBuild(Comp.GetPrimitiveCount(MkSet(eTrackObject)) = Tracks, 'Saved PCB track count differs') then Exit;
    if not RequireBuild(Comp.GetPrimitiveCount(MkSet(eArcObject)) = Arcs, 'Saved PCB arc count differs') then Exit;
    if not RequireBuild(Comp.GetPrimitiveCount(MkSet(eFillObject)) = Fills, 'Saved PCB fill count differs') then Exit;
    if not RequireBuild(Comp.GetPrimitiveCount(MkSet(eRegionObject)) = Regions, 'Saved PCB region count differs') then Exit;
    It := Comp.GroupIterator_Create;
    if not RequireBuild(It <> nil, 'Could not open the saved footprint body iterator') then Exit;
    try
        It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
        Body := It.FirstPCBObject;
        if not RequireBuild(Body <> nil, 'Saved 3D body missing') then Exit;
        if not RequireBuild(Body.Layer = StepLayer, 'Saved 3D body is on the wrong layer') then Exit;
        Model := Body.Model;
        if not RequireBuild(Model <> nil, 'Saved 3D model missing') then Exit;
        if not RequireBuild(Model.Embed and (Model.GetDataSize > 0), 'Saved STEP has no embedded data') then Exit;
        if not RequireBuild(It.NextPCBObject = nil, 'Saved footprint has more than one 3D body') then Exit;
    finally
        Comp.GroupIterator_Destroy(It);
    end;
end;

procedure UpsertFootprint(Lib : IPCB_Library; Board : IPCB_Board; Job, F, Flags, Report : TStringList;
                          IsNew : Boolean);
var
    Comp, Old : IPCB_LibComponent;
    Name, Key : String;
    I, Pads : Integer;
begin
    BuildDetail := 'Reading PCB_COMP';
    if not FindRecord(Job, F, 'PCB_COMP', 5) then Exit;
    Name := F[1];
    Pads := 0;
    BuildDetail := 'Replacing footprint ' + Name;
    Old := FindFootprint(Lib, Name);
    if BuildFailed then Exit;
    if Old <> nil then Lib.RemoveComponent(Old);
    Comp := PCBServer.CreatePCBLibComp;
    if not RequireBuild(Comp <> nil, 'Could not allocate footprint ' + Name) then Exit;
    Comp.Name := Name;
    Comp.Description := F[2];
    Comp.Height := JobMM(F[3]);
    if BuildFailed then Exit;
    { Populate the detached footprint before the editor loads it onto Lib.Board. }
    I := 1;
    while I < Job.Count do
    begin
        SplitRecord(Job[I], F);
        if BuildFailed then Exit;
        Key := F[0];
        BuildDetail := Key + ' at job line ' + IntToStr(I + 1);
        if Key = 'PCB_LAYER_PAIR' then ConfigurePair(Board, F, Report)
        else if Key = 'PCB_PAD' then
        begin
            Pads := Pads + 1;
            I := I + 1;
            if not RequireBuild(I < Job.Count, 'Missing pad flags') then Exit;
            SplitRecord(Job[I], Flags);
            if not RequireFields(Flags, 5) then Exit;
            if not RequireBuild((Flags[0] = 'PCB_PAD_FLAGS') and (StrToInt(Flags[1]) = Pads),
                                'Unmatched pad flags') then Exit;
            AddFootprintPad(Comp, F, Flags);
        end
        else if Key = 'PCB_TRACK' then AddFootprintTrack(Board, Comp, F)
        else if Key = 'PCB_ARC' then AddFootprintArc(Board, Comp, F)
        else if Key = 'PCB_FILL' then AddFootprintFill(Board, Comp, F)
        else if Key = 'PCB_REGION' then AddFootprintRegion(Board, Comp, F)
        else if Key = 'PCB_3D_STEP' then AddFootprintStep(Board, Comp, F)
        else if not RequireBuild((Key = 'SCH_COMP') or (Key = 'PCB_COMP') or (Key = 'SCH_PIN') or
                                 (Key = 'SCH_PARAM') or (Key = 'SCH_PART') or (Key = 'SCH_LINE') or
                                 (Key = 'SCH_ARC') or (Key = 'SCH_ELLIPSE') or (Key = 'SCH_POLY'),
                                 'Unexpected job record: ' + Key) then Exit;
        if BuildFailed then Exit;
        I := I + 1;
    end;
    BuildDetail := 'Registering footprint ' + Name;
    Lib.RegisterComponent(Comp);
    Lib.CurrentComponent := Comp;
    if not RequireBuild(FindFootprint(Lib, Name) <> nil, 'Could not register footprint ' + Name) then Exit;
    if IsNew and not SameText(Name, 'PCBCOMPONENT_1') then
    begin
        Old := FindFootprint(Lib, 'PCBCOMPONENT_1');
        if BuildFailed then Exit;
        if Old <> nil then
            if Old.GetPrimitiveCount(MkSet(ePadObject, eTrackObject, eArcObject, eFillObject,
                                           eRegionObject, eComponentBodyObject, eTextObject)) = 0 then
                Lib.RemoveComponent(Old);
    end;
end;

function ReopenPcbLibrary(Path : String) : IPCB_Library;
var
    IsNew : Boolean;
begin
    Result := nil;
    CloseBuildLibrary(PcbDoc);
    if not RequireBuild(FileExists(Path), 'Saved PcbLib vanished before reopen') then Exit;
    PcbDoc := OpenBuildLibrary('PCBLIB', Path, IsNew);
    if BuildFailed then Exit;
    if not RequireBuild(not IsNew, 'Saved PcbLib vanished before reopen') then Exit;
    Client.ShowDocument(PcbDoc);
    Result := PCBServer.GetCurrentPCBLibrary;
    RequireBuild(Result <> nil, 'Could not get the reopened PCB library interface');
end;

procedure VerifySavedFootprint(Lib : IPCB_Library; Job, F, Report : TStringList);
var
    Comp : IPCB_LibComponent;
    Name : String;
    Pads, Tracks, Arcs, Fills, Regions, StepLayer : Integer;
begin
    if not FindRecord(Job, F, 'PCB_COMP', 5) then Exit;
    Name := F[1];
    BuildDetail := 'Verifying saved footprint ' + Name;
    if not FindRecord(Job, F, 'PCB_3D_STEP', 11) then Exit;
    StepLayer := BuildLayer(F[2]);
    if BuildFailed then Exit;
    Pads := CountJobRecords(Job, 'PCB_PAD');
    Tracks := CountJobRecords(Job, 'PCB_TRACK');
    Arcs := CountJobRecords(Job, 'PCB_ARC');
    Fills := CountJobRecords(Job, 'PCB_FILL');
    Regions := CountJobRecords(Job, 'PCB_REGION');
    Comp := FindFootprint(Lib, Name);
    if BuildFailed then Exit;
    VerifyFootprint(Comp, Pads, Tracks, Arcs, Fills, Regions, StepLayer);
    if BuildFailed or (Report = nil) then Exit;
    Report.Add('PCB_COMPONENT=' + WireEncode(Name));
    Report.Add('PCB_PADS=' + IntToStr(Pads));
    Report.Add('PCB_TRACKS=' + IntToStr(Tracks));
    Report.Add('PCB_ARCS=' + IntToStr(Arcs));
    Report.Add('PCB_FILLS=' + IntToStr(Fills));
    if Regions > 0 then Report.Add('PCB_REGIONS=' + IntToStr(Regions));
    Report.Add('PCB_STEP_BODIES=1');
end;

procedure BuildFootprint(Job, F, Flags, Report : TStringList; Path : String; CloseAfter : Boolean);
var
    Lib : IPCB_Library;
    Board : IPCB_Board;
    IsNew : Boolean;
begin
    BuildStep := 'PCB open';
    PcbDoc := OpenBuildLibrary('PCBLIB', Path, IsNew);
    if BuildFailed then Exit;
    Client.ShowDocument(PcbDoc);
    Lib := PCBServer.GetCurrentPCBLibrary;
    if not RequireBuild(Lib <> nil, 'Could not get the PCB library interface') then Exit;
    Board := Lib.Board;
    if not RequireBuild(Board <> nil, 'Could not get the PCB library board') then Exit;
    BuildStep := 'PCB upsert';
    PCBServer.PreProcess;
    try
        UpsertFootprint(Lib, Board, Job, F, Flags, Report, IsNew);
    finally
        PCBServer.PostProcess;
    end;
    if BuildFailed then Exit;

    BuildStep := 'PCB save';
    SaveBuildLibrary(PcbDoc, Path);
    if BuildFailed then Exit;
    BuildStep := 'PCB reopen';
    Lib := ReopenPcbLibrary(Path);
    if BuildFailed then Exit;
    VerifySavedFootprint(Lib, Job, F, Report);
    if BuildFailed then Exit;
    if CloseAfter then CloseBuildLibrary(PcbDoc);
end;

procedure ReadBatchFootprint(Job, FootprintJob : TStringList; var Index : Integer);
begin
    FootprintJob.Clear;
    FootprintJob.Add(Job[Index]);
    Index := Index + 1;
    while Index < Job.Count do
    begin
        if Pos('PCB_COMP|', Job[Index]) = 1 then Exit;
        FootprintJob.Add(Job[Index]);
        Index := Index + 1;
    end;
end;

procedure ExecutePcbBatchJob(Job, F, Flags, Report : TStringList);
var
    Lib : IPCB_Library;
    Board : IPCB_Board;
    FootprintJob : TStringList;
    Path : String;
    Count, Index, Regions : Integer;
    IsNew, CloseAfter : Boolean;
begin
    BuildStep := 'PCB batch header';
    SplitRecord(Job[0], F);
    if not RequireFields(F, 5) then Exit;
    Count := StrToInt(F[1]);
    Path := F[2];
    if not RequireBuild(SameText(F[3], WireDecode(RESULT_FILE_PATH)), 'Job and config result paths differ') then Exit;
    CloseAfter := F[4] = '1';
    if not RequireBuild((Count > 0) and (CountJobRecords(Job, 'PCB_COMP') = Count),
                        'PCB batch count differs from PCB_COMP records') then Exit;

    BuildStep := 'PCB batch open';
    if not RequireBuild(FileExists(Path), 'PCB batch requires an existing PcbLib') then Exit;
    PcbDoc := OpenBuildLibrary('PCBLIB', Path, IsNew);
    if BuildFailed then Exit;
    if not RequireBuild(not IsNew, 'PCB batch requires an existing PcbLib') then Exit;
    Client.ShowDocument(PcbDoc);
    Lib := PCBServer.GetCurrentPCBLibrary;
    if not RequireBuild(Lib <> nil, 'Could not get the PCB library interface') then Exit;
    Board := Lib.Board;
    if not RequireBuild(Board <> nil, 'Could not get the PCB library board') then Exit;

    FootprintJob := TStringList.Create;
    try
        BuildStep := 'PCB batch upsert';
        Index := 1;
        PCBServer.PreProcess;
        try
            while Index < Job.Count do
            begin
                if not RequireBuild(Pos('PCB_COMP|', Job[Index]) = 1, 'Expected a PCB_COMP record') then Exit;
                ReadBatchFootprint(Job, FootprintJob, Index);
                UpsertFootprint(Lib, Board, FootprintJob, F, Flags, Report, False);
                if BuildFailed then Exit;
            end;
        finally
            PCBServer.PostProcess;
        end;

        BuildStep := 'PCB batch save';
        SaveBuildLibrary(PcbDoc, Path);
        if BuildFailed then Exit;
        BuildStep := 'PCB batch reopen';
        Lib := ReopenPcbLibrary(Path);
        if BuildFailed then Exit;
        Index := 1;
        while Index < Job.Count do
        begin
            ReadBatchFootprint(Job, FootprintJob, Index);
            VerifySavedFootprint(Lib, FootprintJob, F, nil);
            if BuildFailed then Exit;
        end;
        if CloseAfter then CloseBuildLibrary(PcbDoc);
        Report.Add('PCB_BATCH_COUNT=' + IntToStr(Count));
        Regions := CountJobRecords(Job, 'PCB_REGION');
        if Regions > 0 then Report.Add('PCB_REGIONS=' + IntToStr(Regions));
    finally
        FootprintJob.Free;
    end;
end;

procedure ExecuteBuildJob(Job, Fields, Flags, Report : TStringList; ResultPath : String);
var
    JobPath, SchPath, PcbPath : String;
    CloseAfter : Boolean;
begin
    BuildDetail := 'Decoding the job path';
    JobPath := WireDecode(JOB_FILE_PATH);
    if BuildFailed then Exit;
    if FileExists(ResultPath) then
        if not RequireBuild(DeleteFile(ResultPath), 'Could not clear the previous result') then Exit;
    BuildDetail := 'Reading ' + JobPath;
    { TStringList detects the UTF-8 BOM and keeps Unicode job text intact. }
    Job.LoadFromFile(JobPath);
    if not RequireBuild(Job.Count > 0, 'Job is empty') then Exit;
    if Pos('META_SCH_BATCH|', Job[0]) = 1 then
    begin
        ExecuteSchBatchJob(Job, Fields, Report);
        Exit;
    end;
    if Pos('META_PCB_BATCH|', Job[0]) = 1 then
    begin
        ExecutePcbBatchJob(Job, Fields, Flags, Report);
        Exit;
    end;
    if not RequireBuild(Pos('META|', Job[0]) = 1, 'META must be the first job record') then Exit;
    if not FindRecord(Job, Fields, 'META', 6) then Exit;
    Report.Add('PART_ID=' + WireEncode(Fields[1]));
    SchPath := Fields[2];
    PcbPath := Fields[3];
    if not RequireBuild(SameText(Fields[4], ResultPath), 'Job and config result paths differ') then Exit;
    CloseAfter := Fields[5] = '1';
    BuildSymbol(Job, Fields, Report, SchPath, PcbPath, CloseAfter);
    if BuildFailed then Exit;
    BuildFootprint(Job, Fields, Flags, Report, PcbPath, CloseAfter);
end;

procedure PublishBuildReport(Report : TStringList; ResultPath : String);
var
    Pending : String;
    WasPublished : Boolean;
begin
    if ResultPath = '' then Exit;
    Pending := ResultPath + '.tmp';
    WasPublished := False;
    try
        Report.SaveToFile(Pending);
        WasPublished := RenameFile(Pending, ResultPath);
    except
        WasPublished := False;
    end;
    if WasPublished then Exit;
    { Retain a structured temporary report when the final path cannot be published. }
    Report.Values['RESULT_WRITE'] := 'Could not publish result.txt';
    if not BuildFailed then
    begin
        BuildStep := 'write result';
        RequireBuild(False, 'Could not publish result.txt');
        Report.Values['STATUS'] := 'ERROR';
        Report.Values['STEP'] := BuildStep;
        Report.Values['ERROR'] := BuildDetail;
    end;
    try
        Report.SaveToFile(Pending);
    except
        BuildFailed := True;
    end;
end;

procedure RunBuildJob;
var
    Job, Fields, Flags, Report : TStringList;
    ResultPath, Status : String;
begin
    Job := TStringList.Create;
    Fields := TStringList.Create;
    Flags := TStringList.Create;
    Report := TStringList.Create;
    SchDoc := nil;
    PcbDoc := nil;
    BuildFailed := False;
    BuildStep := 'read job';
    BuildDetail := 'Decoding the result path';
    ResultPath := '';
    try
        Report.Add('MECH_PAIR_STATUS=not_started');
        try
            ResultPath := WireDecode(RESULT_FILE_PATH);
            if not BuildFailed then ExecuteBuildJob(Job, Fields, Flags, Report, ResultPath);
        except
            RequireBuild(False, 'AD23 exception while ' + BuildDetail);
        end;

        if BuildFailed then
        begin
            Status := 'ERROR';
            Report.Add('ERROR=' + WireEncode(BuildDetail));
            try
                CloseBuildLibrary(SchDoc);
            except
                Report.Add('SCH_CLOSE=failed');
            end;
            try
                CloseBuildLibrary(PcbDoc);
            except
                Report.Add('PCB_CLOSE=failed');
            end;
        end
        else
        begin
            BuildStep := 'complete';
            Status := 'OK';
        end;
        Report.Insert(0, 'STEP=' + WireEncode(BuildStep));
        Report.Insert(0, 'STATUS=' + Status);
        PublishBuildReport(Report, ResultPath);
    finally
        Report.Free;
        Flags.Free;
        Fields.Free;
        Job.Free;
    end;
end;
