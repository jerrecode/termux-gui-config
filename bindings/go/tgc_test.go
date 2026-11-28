package tgc

import (
	"context"
	"os"
	"strings"
	"testing"
	"time"
)

func TestDecodeAndMatch(t *testing.T) {
	s,err:=Decode(strings.NewReader(`{"schema_version":1,"palette":"oled-blue","icon_pack":"material-design","colors":{},"filetypes":{"image":[".png"],"video":[".ts"],"code":[".ts"],"archive":[".tar.gz"]}}`))
	if err!=nil {t.Fatal(err)}
	for _,pair:=range [][2]string{{"A.PNG","image"},{"A.PNG","media"},{"a.ts","video"},{"a.ts","code"},{"a.tar.gz","archive"},{"plain","unknown"}}{
		if !s.MatchesType(pair[0],pair[1]){t.Fatalf("did not match %v",pair)}
	}
	if s.MatchesType("a.ts","unknown"){t.Fatal("incorrect unknown classification")}
	if _,err=Decode(strings.NewReader(`{"schema_version":2}`));err==nil{t.Fatal("accepted future schema")}
}

func TestInstalledCLI(t *testing.T) {
	if os.Getenv("TGC_INTEGRATION")!="1" {t.Skip("requires installed CLI")}
	ctx,cancel:=context.WithTimeout(context.Background(),10*time.Second)
	defer cancel()
	s,err:=Resolve(ctx,"go-test-consumer")
	if err!=nil{t.Fatal(err)}
	if !s.MatchesType("clip.mp4","media") {t.Fatal("expected video classification")}
	if s.Palette=="" {t.Fatal("missing effective palette")}
}

func TestOutputBound(t *testing.T) {
	b:=&boundedBuffer{limit:4}
	if _,err:=b.Write([]byte("1234"));err!=nil{t.Fatal(err)}
	if _,err:=b.Write([]byte("5"));err==nil{t.Fatal("accepted oversized output")}
	if string(b.Bytes())!="1234"{t.Fatal("buffer exceeded limit")}
}
